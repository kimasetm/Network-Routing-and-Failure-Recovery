# Presentation and demo script (5-7 minutes)

This script goes with `docs/final_presentation.pptx`. The words in quotes are suggestions; say them in your own words. The speaker notes in the slides contain the same points.

**Timing plan**

| Part | Slides | Time |
|---|---|---|
| Introduction and problem | 1-2 | ~1 min |
| Network and algorithms | 3-4 | ~1.5 min |
| Failure recovery | 5 | ~1 min |
| Live demo | 6 | ~2 min |
| Results and conclusion | 7 | ~1 min |
| **Total** | | **~6.5 min** |

---

## Before class (15 minutes before)

1. Open PowerShell in the project folder and start the dashboard:
   ```powershell
   .venv\Scripts\Activate.ps1
   streamlit run app/streamlit_app.py
   ```
2. Open **http://localhost:8501** in the browser. Wait until the map appears (a few seconds).
3. **Warm it up:** click **Find Best Route** once, then **Simulate Failure** on the Failure Recovery tab, then **Restore Network**. The first clicks after starting are slower (in testing, about 118 ms for the first search compared with about 37 ms later). Warming up makes the live numbers steadier.
4. Refresh the page (F5). This resets the simulation to a clean network.
5. Have two windows ready: the slides (PowerPoint) and the browser. Use **Alt+Tab** to switch.
6. Zoom the browser to 90% (Ctrl + minus) if the projector screen is small, so the metrics and map fit.
7. Have the backup video ready (see the end of this document) in case the laptop or projector causes problems.

---

## Slide 1: Title (~30 s)

> "Hi, my project is an AI-powered network routing and failure recovery simulator. It builds a network of 10,000 routers and finds the cheapest route between any two of them with A* Search. It compares A* with Dijkstra's algorithm, and automatically reroutes traffic when routers or links fail. Everything is shown in an interactive dashboard and checked by 168 automated tests."

## Slide 2: Problem and objectives (~30 s)

> "Every message on the internet passes through many routers. A routing system has to find the cheapest path, and keep working when equipment fails. In AI terms this is a search problem: routers are states, links are actions, and link latency is the step cost. I had four objectives: route with A*, compare it with Dijkstra, recover from failures, and visualize everything. The project required at least 10,000 nodes, so I used a 100 by 100 grid."

## Slide 3: Network topology (~40 s)

> "On the left is the real map from my dashboard. Every cell is one router, so this is all 10,000 of them. Each router connects to its neighbours up, down, left and right, which gives 19,800 links. Each link has a cost from 1 to 5 that represents latency. The diagram in the middle shows the real costs in the top-left corner. The network is generated from a fixed seed, so it is identical every time, which makes my tests and results repeatable."

## Slide 4: A* vs Dijkstra (~50 s)

> "A* chooses the router with the lowest f equals g plus h. g is the real cost so far, and h is an estimate of the cost left. My estimate is the Manhattan distance times the cheapest link cost, which is 1, so it can never overestimate. That guarantees A* finds the cheapest route. Dijkstra is the same search without the estimate.
>
> I benchmarked both on nine routes, 15 runs each. They always found the same cost. A* explored a median of 43 percent as many routers and was faster on 7 of 9 routes. But look at corner to corner: A* explored 9,997 routers, almost all of them, and Dijkstra was about 24 percent faster. The estimate assumes every step costs 1 while real links average about 3, so on very long routes it barely helps. A* is not automatically faster."

## Slide 5: Failure recovery (~60 s)

> "Recovery works in four steps. Find the best route, a router or link fails, check if the route used it, and if so recalculate. Failed parts are removed from the graph the algorithm searches, so they can never be chosen.
>
> Here is a real example: on the route from corner to corner, router 49, 51 failed. The new route goes around it, and the cost only went from 348 to 349. If the destination is completely cut off, the simulator says 'No available route'.
>
> I also tested random failures with 20 long routes per level. With up to 20 percent of all routers down, every route recovered. At 40 percent the grid breaks apart and only 4 of 20 routes were still possible."

## Slide 6: Live demo (~2 min)

> "Now let me show you the dashboard."

Switch to the browser (**Alt+Tab**) and follow these steps.

| Step | Do this | Say this | You should see |
|---|---|---|---|
| 1 | Stay on **Network Overview** | "This is the full network: 10,000 routers, 19,800 connections, and the status is Healthy. Each cell is a router." | Cards: 10,000 / 19,800 / 0 failed / Healthy |
| 2 | In the sidebar, check **Preset route** = *Corner to corner* and **A\*** is selected. Click **Find Best Route**, then open the **AI Pathfinding** tab | "A* found the cheapest route from the top-left to the bottom-right corner." | Cost **348**, 200 hops, about 9,997 nodes explored, blue route on the map |
| 3 | Open **Failure Recovery**. Leave *Router* and *On current route* selected. Click **Simulate Failure** | "Now I fail a router in the middle of the route. The simulator immediately finds a new route around it." | Original cost **348**, recovered cost **349 (+1)**, recalculation time in ms, green route around a red X; the zoomed view shows the failed router |
| 4 | Optional, if time allows: under *Custom*, enter row **98**, column **99**, click **Simulate Failure**; then row **99**, column **98**, **Simulate Failure** | "If I cut off the destination completely, there is no route, and the dashboard says so." | **"No available route"**, status **Partitioned** |
| 5 | Click **Restore Network** | "Restore brings every router back, and the original route returns." | Status **Healthy**, cost back to 348 |
| 6 | Open **Algorithm Comparison**, click **Run Comparison** (takes a few seconds) | "This runs A* and Dijkstra on the same nine routes. Same cost every time; A* explores fewer routers; but Dijkstra wins on the corner-to-corner routes." | "Same minimum cost: Yes", table, time and nodes-explored charts |

Then switch back to the slides.

**Tips:**
- The exact milliseconds will differ from the slides; timings depend on the laptop. The costs (348, 349) and node counts are always the same.
- If something goes wrong, refresh the page (F5) to reset, or show slide 6's screenshot and the backup video.

## Slide 7: Results and conclusion (~45 s)

> "To sum up: all 168 tests pass, including tests on the full 10,000-router network. A* and Dijkstra always found the same cost; A* explored about 43 percent as many routers and was faster on 7 of 9 routes. Every test route recovered with up to 20 percent of routers failed.
>
> What I learned: a heuristic can be safe but still weak, so measure instead of assuming; and testing found real bugs I would have missed. Next, I would try real internet topologies, stronger heuristics, and incremental replanning like D* Lite. Thank you. I'm happy to take questions."

---

## Likely questions and short answers

- **Why is your heuristic admissible?**
  > "Every link costs at least 1 per grid step, and any path needs at least the Manhattan distance in steps, so the real cost is never less than h. I calculate the scale from the graph rather than assuming it, and my tests check it against exact distances for every router."
- **Why not use a stronger heuristic?**
  > "To stay admissible it must assume the cheapest link. A stronger one, like landmarks (ALT), is a future improvement."
- **Did you use NetworkX's shortest path?**
  > "Only in the tests, as an independent check. My A* and Dijkstra are my own code."
- **How do you know the timing results are fair?**
  > "Same network and routes, a warm-up run, 15 timed runs, alternating which algorithm goes first, and the median. The winners were the same in four separate benchmark runs."
- **Are the failures real?**
  > "No, they are simulated in memory. Nothing touches real network devices."

---

## Recording a backup video

Record the demo the day before, in case the live demo fails in class.

1. Start the dashboard as described in "Before class", warm it up, then refresh the page.
2. Start a screen recorder:
   - **Windows:** press **Windows + Alt + R** to start and stop recording with Xbox Game Bar. Videos are saved to `Videos\Captures`. Press **Windows + G** first if Game Bar asks for permission. Or use the **Snipping Tool**'s Record option (**Windows + Shift + R**), which can record just a region of the screen.
   - **Any computer:** OBS Studio (free) with a "Display Capture" source.
3. Follow demo steps 1-6 above, saying the lines out loud (or record silently and narrate in class). Aim for about 2 minutes.
4. Stop recording and watch it once to check the text is readable.
5. Save a copy on a USB drive or cloud storage. Don't commit the video to GitHub, because video files are large.
6. In class, if the live demo fails, say "I'll show a recording of the same demo instead" and play the video.
