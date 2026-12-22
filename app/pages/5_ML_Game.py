import streamlit as st
import pandas as pd
import time
import random
from sqlalchemy import text
import os

from dotenv import load_dotenv 

# --- NEW: IMPORT FROM MODULAR UTILS ---
from utils.db import engine
from utils.ml_models import ml_plot_png, get_linear_regression_prediction

# --- 1. CONFIGURATION & SECRETS ---
load_dotenv()
SECRET_GAME_PWD = os.getenv("GAME_PASSWORD").strip()
SECRET_ADMIN_PWD = os.getenv("ADMIN_PWD").strip()

st.set_page_config(page_title="ML Prediction Game", layout="wide", initial_sidebar_state="collapsed")

# --- 2. GAME LOGIC & STATE MACHINE ---
def check_and_transition_state():
    with engine.connect() as conn:
        state = pd.read_sql("SELECT * FROM game_state WHERE id = 1", conn).iloc[0]
        now = time.time()
        timer_done = state['timer_ends_at'] > 0 and now >= state['timer_ends_at']

        # End the round early when every player who joined has already submitted a guess.
        # If even one player has not guessed yet, the round waits for the timer as before.
        if state['status'] == 'playing' and not timer_done:
            total, guessed = conn.execute(text(
                "SELECT COUNT(*), COALESCE(SUM(CASE WHEN has_guessed = 1 THEN 1 ELSE 0 END), 0) FROM players"
            )).one()
            timer_done = total > 0 and guessed >= total

        if timer_done and state['status'] != 'processing':
            lock_query = text("UPDATE game_state SET status = 'processing' WHERE id = 1 AND status = :status")
            result = conn.execute(lock_query, {"status": state['status']})
            
            if result.rowcount > 0:
                if state['status'] == 'joining':
                    player_count = conn.execute(text("SELECT COUNT(*) FROM players")).scalar()
                    if player_count == 0:
                        conn.execute(text("UPDATE game_state SET status='setup', timer_ends_at=0 WHERE id=1"))
                    else:
                        start_next_round(conn, state, 1)
                
                elif state['status'] == 'playing':
                    score_current_round(conn, state)
                    if state['current_round'] >= state['total_rounds']:
                        conn.execute(text("UPDATE game_state SET status='finished', timer_ends_at=0 WHERE id=1"))
                    else:
                        start_next_round(conn, state, int(state['current_round']) + 1)
                
                conn.commit()
                return True
    return False

def start_next_round(conn, state, round_num):
    target = round(random.uniform(state['min_hour'], state['max_hour']), 1)
    
    # --- NEW: USES IMPORTED ML LOGIC ---
    ai_answer = get_linear_regression_prediction(target)
    ends_at = time.time() + state['round_wait_time']
    
    conn.execute(text("""
        UPDATE game_state
        SET status='playing', current_round=:round_num, target_hour=:target,
            actual_answer=:ai_answer, timer_ends_at=:ends_at
        WHERE id=1
    """), {"round_num": int(round_num), "target": float(target),
           "ai_answer": float(ai_answer), "ends_at": float(ends_at)})
    conn.execute(text("UPDATE players SET has_guessed=FALSE, current_guess=-1"))

def score_current_round(conn, state):
    conn.execute(text("""
        UPDATE players
        SET total_score = total_score + CASE
            WHEN has_guessed = 1 AND (100 - ABS(current_guess - :answer)) > 0
            THEN ROUND(100 - ABS(current_guess - :answer), 1)
            ELSE 0
        END
    """), {"answer": float(state['actual_answer'])})

def load_state():
    with engine.connect() as conn:
        return pd.read_sql("SELECT * FROM game_state WHERE id = 1", conn).iloc[0]


check_and_transition_state()
state = load_state()


# --- LIVE REFRESH (replaces the old "time.sleep(1); st.rerun()" loops) ---
# The old loops reran the WHOLE page every 1-2 s for as long as a tab stayed open, even
# when nobody was playing. Now only the small live part (timer, player list) refreshes,
# and auto-refresh stops when nothing has changed for 10 minutes, so a forgotten tab
# no longer keeps the server and the database busy (and lets Railway App Sleeping work).
LIVE_REFRESH_SEC = 1          # timers / player lists during a game
WAITING_REFRESH_SEC = 3       # student waiting for the teacher to open the lobby
MAX_IDLE_REFRESH_SEC = 600    # pause auto-refresh after 10 minutes without any change


def _state_key(s):
    return (str(s['status']), int(s['current_round']))


def live_section(render, every):
    """Draw render(state) and refresh only that part every `every` seconds.

    When the game moves to another status or round, the whole page reruns once to show
    the new screen. Forms and the plot stay outside this part, so they are not redrawn.
    """
    page_key = _state_key(state)
    if st.session_state.get('live_key') != page_key:
        st.session_state['live_key'] = page_key
        st.session_state['live_since'] = time.time()

    if time.time() - st.session_state['live_since'] > MAX_IDLE_REFRESH_SEC:
        render(state)
        st.info("⏸️ Auto-refresh paused: nothing changed for 10 minutes.")
        if st.button("🔄 Check again"):
            st.session_state['live_since'] = time.time()
            st.rerun()
        return

    @st.fragment(run_every=every)
    def _live():
        check_and_transition_state()
        current = load_state()
        if (_state_key(current) != page_key
                or time.time() - st.session_state['live_since'] > MAX_IDLE_REFRESH_SEC):
            st.rerun()  # new status/round (or idle too long): redraw the whole page
        render(current)

    _live()


## --- 3. ROUTING (Teacher vs Student Link) ---
# --- 3. ROUTING (Role Selection) ---
st.title("🏆 Machine Learning Prediction Arena")
role = st.radio("Select Your Role to Enter:", ["🎓 I am a Student", "👨‍🏫 I am the Teacher (Admin)"], horizontal=True)
st.markdown("---")
if role == "👨‍🏫 I am the Teacher (Admin)":
    st.sidebar.title("👨‍🏫 Teacher Login")
    
    # Initialize login state if it doesn't exist
    if 'teacher_logged_in' not in st.session_state:
        st.session_state['teacher_logged_in'] = False

    # The Login Check
    if not st.session_state['teacher_logged_in']:
        teacher_pwd = st.sidebar.text_input("Admin Password", type="password")
        if st.sidebar.button("Login"):
            if teacher_pwd.lower() == SECRET_ADMIN_PWD.lower():
                st.session_state['teacher_logged_in'] = True
                st.rerun()
            else:
                st.sidebar.error("Incorrect Password!")
        
        st.info("👈 Please log in on the sidebar to access the Control Center.")
        st.stop()
        
    # Optional: Add a logout button for security
    if st.sidebar.button("Logout"):
        st.session_state['teacher_logged_in'] = False
        st.rerun()
        
    # --- TEACHER DASHBOARD ---
    st.header("👨‍🏫 Game Control Center")

    if state['status'] in ['joining', 'playing']:
        if st.button("🛑 Stop Game & Return to Setup", type="primary"):
            with engine.connect() as conn:
                conn.execute(text("UPDATE game_state SET status='setup', timer_ends_at=0 WHERE id=1"))
                conn.execute(text("DELETE FROM players"))
                conn.commit()
            st.rerun()
    
    if state['status'] == 'setup' or state['status'] == 'finished':
        st.header("⚙️ Game Setup & Concept Explanation")
        st.subheader("📊 How the Game Works")
        st.markdown("""
        **Teacher Script:** "Look at the blue dots. These are past students. The red line is our AI's 'Line of Best Fit'. 
        When the game starts, the AI will pick a random Study Hour. Your goal is to guess exactly how many marks the red line predicts!"
        """)
        
        st.image(ml_plot_png(), width="stretch")
        st.markdown("---")

        with st.form("setup_form"):
            col1, col2 = st.columns(2)
            with col1:
                exp_students = st.number_input("Number of Players", 1, 50, int(state.get('expected_students', 2)))
                tot_rounds = st.number_input("Number of Rounds", 1, 20, 5)
                join_wait = st.number_input("Waiting time to join (sec)", 10, 300, 40)
            with col2:
                min_h = st.number_input("Min Study Hours", 1.0, 20.0, 1.0)
                max_h = st.number_input("Max Study Hours", 1.0, 20.0, 10.0)
                round_wait = st.number_input("Round Time Limit (sec)", 10, 120, 40)
            
            if st.form_submit_button("🚀 Start Game / Open Lobby"):
                ends_at = time.time() + join_wait
                with engine.connect() as conn:
                    conn.execute(text("DELETE FROM players"))
                    conn.execute(text("""
                        UPDATE game_state SET
                        status='joining', expected_students=:exp_students, total_rounds=:tot_rounds,
                        min_hour=:min_h, max_hour=:max_h, join_wait_time=:join_wait,
                        round_wait_time=:round_wait, timer_ends_at=:ends_at WHERE id=1
                    """), {"exp_students": int(exp_students), "tot_rounds": int(tot_rounds),
                           "min_h": float(min_h), "max_h": float(max_h), "join_wait": int(join_wait),
                           "round_wait": int(round_wait), "ends_at": float(ends_at)})
                    conn.commit()
                st.rerun()

    elif state['status'] == 'joining':
        st.header("⏳ Waiting for Players...")
        st.success("**Tell students to go to the website and select 'I am a Student' to join!**")
        
        if st.button("🚀 Force Start Game Now", type="primary"):
            with engine.connect() as conn:
                conn.execute(text("UPDATE game_state SET timer_ends_at=1 WHERE id=1"))
                conn.commit()
            st.rerun()

        def show_lobby(s):
            remaining = max(int(s['timer_ends_at'] - time.time()), 0)
            st.metric("Time until Game Starts", f"{remaining} sec")
            with engine.connect() as conn:
                players = pd.read_sql("SELECT name, location FROM players", conn)
            st.write(f"Joined: {len(players)} / {s['expected_students']}")
            st.dataframe(players, use_container_width=True)

        live_section(show_lobby, LIVE_REFRESH_SEC)

    elif state['status'] == 'playing':
        col1, col2 = st.columns([2, 1])
        with col1:
            st.header(f"🎮 Round {state['current_round']} of {state['total_rounds']}")
            st.image(ml_plot_png(), width="stretch")
        with col2:
            def show_round(s):
                remaining = max(int(s['timer_ends_at'] - time.time()), 0)
                st.metric("⏳ Time Remaining", f"{remaining} sec")
                st.info(f"🎯 Target Study Hours: **{s['target_hour']}**")
                with engine.connect() as conn:
                    players = pd.read_sql("SELECT name, has_guessed FROM players", conn)
                st.write(f"Guesses Locked: {len(players[players['has_guessed']==True])} / {len(players)}")
                st.dataframe(players, use_container_width=True)

            live_section(show_round, LIVE_REFRESH_SEC)

# --- 4. STUDENT DASHBOARD ---
elif role == "🎓 I am a Student":
    st.header("🎓 Student Portal")
    
    if state['status'] == 'setup':
        def show_waiting(s):
            st.info("The teacher has not started the game yet. Please wait.")

        live_section(show_waiting, WAITING_REFRESH_SEC)

    elif state['status'] == 'joining':
        st.header("👋 Join the Game Lobby")

        def show_countdown(s):
            remaining = max(int(s['timer_ends_at'] - time.time()), 0)
            st.metric("Game starts in:", f"{remaining} sec")

        live_section(show_countdown, LIVE_REFRESH_SEC)

        with st.form("join_form"):
            name = st.text_input("Your Name (Mandatory)*")
            loc = st.text_input("Your Location (Optional)")
            if st.form_submit_button("Join Game"):
                if name:
                    with engine.connect() as conn:
                        try:
                            conn.execute(text("INSERT INTO players (name, location) VALUES (:name, :loc)"),
                                         {"name": name, "loc": loc})
                            conn.commit()
                            st.session_state['student_name'] = name 
                            st.success("Joined! Waiting for game to start...")
                        except:
                            st.session_state['student_name'] = name
                            st.success("Welcome back! Waiting for game to start...")
                else:
                    st.error("Name is required!")

    elif state['status'] == 'playing':
        col1, col2 = st.columns([2, 1])
        with col1:
            st.header(f"Round {state['current_round']} / {state['total_rounds']}")
            st.image(ml_plot_png(), width="stretch")
        with col2:
            def show_timer(s):
                remaining = max(int(s['timer_ends_at'] - time.time()), 0)
                st.metric("⏳ Time Remaining", f"{remaining} sec")

            live_section(show_timer, LIVE_REFRESH_SEC)
            st.info(f"🎯 Predict marks for: **{state['target_hour']} hours**")

            with st.form("guess_form"):
                saved_name = st.session_state.get('student_name', '')
                name = st.text_input("Verify Your Name:", value=saved_name)
                guess = st.number_input("Your Guess (Marks):", 0.0, 150.0, 50.0)
                
                if st.form_submit_button("Submit Guess"):
                    if name:
                        with engine.connect() as conn:
                            conn.execute(text("UPDATE players SET current_guess=:guess, has_guessed=TRUE WHERE name=:name"),
                                         {"guess": float(guess), "name": name})
                            conn.commit()
                        st.success("Guess Locked!")
                    else:
                        st.error("Name is missing!")

# --- 5. FINISHED STATE ---
if state['status'] == 'finished':
    st.empty()
    st.markdown("<h1 style='text-align: center; font-size: 50px;'>🏁 Final Results!</h1>", unsafe_allow_html=True)
    
    with engine.connect() as conn:
        leaderboard = pd.read_sql("SELECT name, location, total_score FROM players ORDER BY total_score DESC", conn)
    
    if len(leaderboard) > 0:
        st.balloons()
        leaderboard.index = leaderboard.index + 1
        st.dataframe(leaderboard, use_container_width=True)
        
    # if not is_student_link and st.button("🔄 Reset Server for New Game"):
    # if role == "👨‍🏫 I am the Teacher (Admin)" and st.button("🔄 Reset Server for New Game"):
    #     with engine.connect() as conn:
    #         conn.execute(text("UPDATE game_state SET status='setup' WHERE id=1"))
    #         conn.commit()
    #     st.rerun()
    if role == "👨‍🏫 I am the Teacher (Admin)" and st.session_state.get('teacher_logged_in', False) and st.button("🔄 Reset Server for New Game"):
        with engine.connect() as conn:
            conn.execute(text("UPDATE game_state SET status='setup' WHERE id=1"))
            conn.commit()
        st.rerun()