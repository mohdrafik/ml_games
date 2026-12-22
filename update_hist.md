# Update history — ml_games (streamlit_ml_demo)

## 2026-12-22 — Fix the failed Railway build + SQLite as the game's database

### 1. Why the Railway deploy failed, and the fix: new file `mise.toml`
- **Error in the Railway build log:**
  `mise ERROR Failed to install core:python@3.11.9: No GitHub artifact attestations found for python@3.11.9`
- **Cause:** Railway builds with Railpack, which installs Python through a tool called *mise*. Newer mise versions refuse Python builds without "GitHub artifact attestations". It's a Railway/build-tool change, **not** a problem in the game code; it fails before any of the code runs.
- **Fix:** new file `mise.toml` with
  ```
  [settings]
  python.github_attestations = false
  ```
  This is the same fix the portfolio repo has used since Aug 2026 (commit `7bcc1b0`).
- **Also noticed:** the failed build ran the old start command, without the newer Procfile flags. So that deploy was built from an older commit or a redeploy. Your latest commit does contain the new Procfile.

### 2. SQLite is now the game's only database: `app/utils/db.py`
- **New heading `DATABASE: SQLite (current)`:**
  - The game always uses a SQLite file:
    - **Railway with a volume** on ml_games: `<volume>/game_database.db`, which survives redeploys.
    - **Railway without a volume:** `game_database.db` in the app folder. It starts fresh after each redeploy or wake-up, so old leaderboards are lost.
    - **Locally:** `game_database.db`, as before.
    - **`GAME_DB_FILE`** can point to another file; the tests use this.
  - `timeout=15`, so several students submitting at once wait instead of failing with "database is locked".
  - WAL mode: reads don't block writes.
- **New heading `PREVIOUS: MySQL on Railway (kept for reference, not used)`:** the old `DATABASE_URL` / MySQL lines, as comments.
- **The `DATABASE_URL` variable is now ignored.** Even if it still points to MySQL in Railway, the game doesn't use it.
- **`requirements.txt`:** `PyMySQL==1.1.3` is commented out under a `PREVIOUS: MySQL driver` note.
- **No data is copied from MySQL.** The game only keeps live game state, so a fresh start is fine.

### Tests run (local, temporary files only)
- **Full game test:** all 8 groups pass. The answer equals the drawn line (2.6 h gives 23.3), and the SQL-injection name is stored as text.
- **Early-round-end test:** all 5 cases pass.
- **Database location:**
  - With a volume: `<volume>/game_database.db`, journal mode `wal`.
  - Without a volume: `game_database.db`.
  - A `DATABASE_URL` pointing to MySQL is ignored.
- Your own `game_database.db` was not touched.

## 2026-12-22 — Scoring now uses the red line that is drawn

### Why
The game draws a red regression line fitted to noisy blue dots (≈ 4.21 × hours + 12.32), but it scored guesses against the formula 4.5 × hours + 12. A student who read the line perfectly couldn't get 100 points: for example, 98.6 at 6 hours, and about 2.6 marks off at 10 hours. The teacher script says "guess what the red line predicts", so the score should match the line.

### What changed: `app/utils/ml_models.py`
- **`_training_data()`:** the blue dots, defined in one place (same seed 42, same data as before).
- **`_fitted_line()`:** fits the regression line once and keeps its slope and intercept (`lru_cache`).
- **`get_linear_regression_prediction(hours)`** now returns the **red line's value**: `slope × hours + intercept`, rounded to 1 decimal. Before, it returned `4.5 × hours + 12`.
- **`draw_ml_plot()`** draws the red line from the same `_fitted_line()`. **The picture is unchanged** (checked: same line as before).
- **Effect:** at 6.0 hours the correct answer is now **37.6** (was 39.0), and at 10.0 hours **54.4** (was 57.0). A student who reads the line exactly gets **100**.

### README
The scoring section now shows `correct answer ≈ 4.21 × study hours + 12.32 (rounded to 1 decimal)`. The example uses 37.6 (guesses 37.6, 40.1, 28.6 and 150 give 100, 97.5, 91 and 0). The note about the mismatch is replaced by a short explanation of why the fitted line differs from the generating formula.

### Tests run (local, temporary SQLite only)
- Full game test: the round 1 answer equals the drawn line's value (5.4 h gives 35.1), and that exact guess scores 100.0. All 8 groups pass.
- Early-round-end test: all 5 cases still pass.

## 2026-12-22 — README: how the game score is calculated
- **New README section:** "🎯 ML Prediction Game: How the Score Is Calculated", placed before "Getting Started". It covers:
  - the correct answer `4.5 × hours + 12`
  - the round score `100 − |guess − answer|`, never below 0, and 0 for no guess
  - the total score and the winner
  - the best score: 100 per round, 100 × rounds per game
  - a worked example
- **Checked against the code:** the example values match `score_current_round()`.
- **Found while checking:** the red line drawn in the game is fitted to noisy dots (≈ 4.21 × hours + 12.32), but scoring uses the exact formula 4.5 × hours + 12. A student who reads the line perfectly can't reach 100; for example, 98.6 at 6 hours. The README notes this. *(Fixed in the entry above: scoring now uses the drawn line.)*

## 2026-12-22 — A round ends early when every player has guessed

### Why
Before, every round waited for its full timer, even if all students had already submitted a guess.

### What changed: `app/pages/5_ML_Game.py`, function `check_and_transition_state()`
- **During a round (`playing`),** if the timer hasn't finished yet, it counts the players and how many have `has_guessed = 1`. This is one small query.
  - **All players have guessed** (and at least one player exists): the round ends right away. Scoring and the next round (or `finished` after the last round) work exactly as when the timer ends.
  - **At least one player hasn't guessed:** nothing changes, and the round waits for the timer as before.
- **The next round** gets a fresh timer (`round_wait_time`), as before.
- **The lobby (`joining`) isn't affected.** It still waits for its timer or the teacher's "Force Start".
- **For players on screen:** the player who submits the last guess, and everyone else, see the next round within about 1 second. That comes from the live refresh added earlier.

### Tests run (local, temporary SQLite only)
New test, 2 players and a round timer one hour away:
1. Only 1 of 2 guessed: the round stays at 1, and no points are given yet.
2. Both guessed: round 2 starts at once with a new 40 s timer. The scores are correct (100 and 90), were given once, and the guesses were reset.
3. Nobody guessed: the round waits, and ends only when the timer runs out.
4. Last round, both guessed: the status becomes `finished` at once.
5. The lobby with guesses set doesn't start early.

The earlier full test suite (8 groups) still passes.

**Note:** a student who joined and then left the game, without guessing, makes the round wait for the timer. That's expected, because not all players have answered.

## 2026-12-22 — Security, memory and "always busy" fixes

### Why
Railway billing jumped from about $5 to $10–14 a month. Almost all of the bill is RAM:
- **MySQL** holds ~520 MB, 24/7.
- **ml_games** holds ~500 MB, 24/7.
- **The portfolio web app** holds ~100 MB.

A code review of ml_games found four problems:
1. **Security:** player names and locations were pasted straight into SQL. Anyone could run their own SQL, on the same MySQL service that holds the portfolio data.
2. **Endless reloads:** the game page reloaded itself every 1–2 seconds for as long as a tab stayed open, even with no game running. This kept the server and MySQL busy, and would stop Railway's App Sleeping from ever kicking in.
3. **Memory leak:** a new matplotlib figure was created on every reload and never freed.
4. **Production settings:** Streamlit's file watcher was still on in production.

All changes are local and **not committed**. Commit and push them yourself.

### Step 1: Safe SQL (bound parameters): `app/pages/5_ML_Game.py`
Every query that contains a value now sends it as a parameter (`:name`) instead of building the SQL text with an f-string. Queries changed:
- the "lock" update in `check_and_transition_state()`
- `start_next_round()`: round, target, AI answer, timer
- `score_current_round()`: the correct answer
- the teacher's "Start Game / Open Lobby" form (all settings)
- a student joining: name, location
- a student guessing: guess, name

Results:
- **Behaviour is unchanged.**
- A name like `Bob'); DROP TABLE players;--` is now stored as plain text. Tested.

### Step 2: Draw the plot only once: `app/utils/ml_models.py`, `app/pages/1_Linear_Regression.py`
- **`draw_ml_plot()`** now builds the figure with `matplotlib.figure.Figure`, not `pyplot`, so it is freed from memory automatically. It uses `np.random.RandomState(42)`, which gives the same data as before.
- **New `ml_plot_png()`** (cached with `@st.cache_data`): the plot never changes, so it is drawn once as a PNG and reused for every player and every refresh.
- **The game page** shows it with `st.image(ml_plot_png(), width="stretch")` instead of `st.pyplot(draw_ml_plot())` (3 places).
- **Linear Regression page:** added `plt.close(fig)` after `st.pyplot(fig)`. Before, every slider change left one more figure in memory.

### Step 3: No more endless reloads: `app/pages/5_ML_Game.py`
**Removed:** every `time.sleep(1); st.rerun()` / `time.sleep(2); st.rerun()` loop (5 places).

**Added:**
- `load_state()`
- `live_section(render, every)`, with these settings:
  - `LIVE_REFRESH_SEC = 1`: timer and player lists during a game
  - `WAITING_REFRESH_SEC = 3`: a student waiting for the teacher (was 2 s, forever)
  - `MAX_IDLE_REFRESH_SEC = 600`: auto-refresh pauses after 10 minutes with no change in the game. The page then shows "⏸️ Auto-refresh paused" and a **🔄 Check again** button.

**How `live_section` works:**
- Only the small live part (timer, player list) refreshes, using `st.fragment(run_every=...)`.
- The plot and the forms are no longer redrawn every second. Students can type without the page jumping, and less data is sent.
- When the game moves to a new status or round, the whole page reloads once to show the new screen.

**Small layout changes:**
- Teacher lobby: the "Force Start Game Now" button now sits above the timer and player list. They used to be side by side.
- Student round screen: the timer is now above the "Predict marks for" box.

### Step 4: Production flags: `Procfile`
```
web: streamlit run app/main.py --server.port $PORT --server.address 0.0.0.0 --server.headless true --server.fileWatcherType none --browser.gatherUsageStats false
```
- **File watcher off:** the server no longer watches the code files for changes, which only matters during development.
- **Headless:** suitable for a server.
- **No usage statistics.**

### Tests run (local only)
- **Setup:** a temporary SQLite database, with `DATABASE_URL`, `GAME_PASSWORD` and `ADMIN_PWD` set to test values first, so the real `.env` and Railway MySQL were never used. The repo's own `game_database.db` was not touched.
- **Compile:** `py_compile` succeeded for the 3 changed Python files.
- **Streamlit `AppTest`, all passed:**
  1. Student page in "setup": shows the waiting message, no errors.
  2. Teacher login (password still case-insensitive, as before); the setup screen shows the plot image.
  3. The teacher opens the lobby, and the status becomes `joining`.
  4. A student joins with the name `Bob'); DROP TABLE players;--`. It's stored as plain text and the table is intact.
  5. The lobby timer ends, round 1 starts, and the AI answer equals `target × 4.5 + 12`.
  6. An exact guess scores 100 points, and round 2 starts.
  7. The last round ends, and the status becomes `finished`.
  8. After more than 10 minutes with no change, the page shows "Auto-refresh paused" and the "Check again" button.
  9. The Linear Regression page works, including a slider change, and no matplotlib figures are left open.

**Not tested:**
- the live once-per-second refresh in a real browser (`AppTest` doesn't run the timers)
- running against MySQL

### Not changed (left as is)
- `st.dataframe(..., use_container_width=True)` gives a deprecation notice. It still works with the pinned Streamlit 1.57.
- The admin password check ignores upper/lower case (`.lower()` on both sides).
- `os.getenv("GAME_PASSWORD").strip()` crashes if `GAME_PASSWORD` isn't set. The value isn't used anywhere.
- Empty placeholder files: pages 2–4, components, config and several utils.
- `packages.txt` was already staged for deletion before these changes, and is untouched.

### Next steps (in Railway, done by you)
1. **Commit and push** these changes. ml_games redeploys. Play a short test game.
2. **Move the game off MySQL:** in **ml_games → Variables**, delete `DATABASE_URL` and click **Deploy**. The app then uses its own SQLite file (`game_database.db`).
   - That file is reset on every redeploy or wake-up. Fine for a live game, but leaderboards don't persist.
   - **To keep them:** attach a volume to ml_games at `/data` and set `DATABASE_URL=sqlite:////data/game.db` instead.
3. **App Sleeping:** **ml_games → Settings → Serverless**, turn it on, then **Deploy**.
   - It sleeps after about 10 minutes with no open tabs, and starts again when someone opens ml.mohrafik.it.
   - The first load after sleeping takes about 10–30 seconds.
4. **Then the portfolio:** add a `/data` volume and `DB_ENGINE=sqlite` (see the portfolio repo).
5. **After a few days:** back up `/pos` (its JSON export), then delete the **MySQL** service.

**Expected result:** MySQL gone (about −$5/month), and ml_games asleep most of the time (another −$2.5–5). That puts usage inside the $5 Hobby plan.

### Rollback
- **Code:** `git checkout -- Procfile app/` before committing, or `git revert <commit>` after.
- **Database:** to go back to MySQL, set the `DATABASE_URL` variable back to its old value.

---

## Related changes in the portfolio repo (flaskhindi, branch `upgrade`), Dec 2026
For reference; all committed by you (latest: `b0ef65a`).
- **SQLite option:** opt-in SQLite on a Railway volume (`DB_ENGINE=sqlite`), with a one-time copy from MySQL (`db_sqlite.py`).
- **PDF uploads:** stored on the volume, so they survive redeploys.
- **Visitor logging:** skips bots and 404s and logs one row per IP per day. The visitor map is counted in SQL.
- **gunicorn:** 1 worker, 4 threads, restarted every ~500 requests (memory dropped from ~160 MB to ~100 MB).
- **Map tiles:** switched from CARTO (now needs an API key) to OpenStreetMap.
- **Footer map:** `/api/visitor_coords` is cached for 5 minutes (`app.py`, commit `b0ef65a`).
