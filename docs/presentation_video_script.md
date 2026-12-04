# Short presentation: script and example video

This went with the 6-slide simple presentation, which has now been removed from the project (use `docs/final_presentation.pptx` instead). It had 6 simple slides in a dark network-dashboard style, with a live demo in the middle. The whole talk takes about **5½ minutes**. Each slide's speaker notes contain the same words as below.

**Example video:** `media/example_presentation_video.mp4` (5 min 17 s), with subtitles in `media/example_presentation_video.srt`.
- **What's in it:** the simple slides, a real screen recording of the dashboard demo, and narration made with the Windows text-to-speech voice. Use it to rehearse the timing, or as a backup if the live demo fails.
- **Why it isn't on GitHub:** it's a large file, so it's kept on this computer only (`media/` is in `.gitignore`).
- **For class:** present in your own voice. You can also record your own version (see the end of this document).

## Timing

| # | Slide | Time in example video |
|---|---|---|
| 1 | Title | 0:00 – 0:30 |
| 2 | The problem | 0:30 – 1:11 |
| 3 | A\* vs Dijkstra | 1:11 – 2:10 |
| 4 | Failure recovery | 2:10 – 3:03 |
| 5 | Live demo (intro + dashboard) | 3:03 – 4:37 |
| 6 | What I found | 4:37 – 5:17 |

Speaking a little slower than the computer voice and pausing for the room takes you to about 6 minutes, which is still inside 5–7.

## What to say

### Slide 1 – Title
> Hi everyone. My project is an AI-powered network routing and failure recovery simulator. It builds a computer network with 10,000 routers. It uses A* Search to find the cheapest route between any two routers. It compares A* with Dijkstra's algorithm. And when a router or a link fails, it finds a new route automatically.

### Slide 2 – The problem
> Here is the problem. Every message on the internet travels through many routers. A routing system has to find the cheapest path, and it has to keep working when equipment breaks. For AI, this is a search problem. The routers are the states, the links are the actions, and the delay on each link is the cost. My network is a 100 by 100 grid, so it has 10,000 routers and 19,800 links. Each link has a cost from 1 to 5.

### Slide 3 – A\* vs Dijkstra
> A* chooses the next router using f equals g plus h. g is the real cost so far. h is a guess of the cost that is left. My guess is the number of grid steps to the goal, times the cheapest link cost, which is 1. This guess is never too high, so A* always finds the cheapest route. Dijkstra's algorithm is the same search, but without a guess. I tested both on nine routes. They always found the same cost. A* looked at only 43 percent as many routers, and it was faster on 7 of the 9 routes. But on the longest routes, from one corner to the other, the guess did not help much, and Dijkstra was faster. So A* is not always faster.

### Slide 4 – Failure recovery
> Next, failure recovery. First, the program finds the best route. Then a router or a link fails. If the failure is on the route, the program searches again and goes around it. Failed parts are removed from the network, so they can never be used. In this example, a router in the middle of the route failed, and the new route cost only 1 more: 349 instead of 348. If a router is completely cut off, the program says: no available route. I also tested random failures. With up to 20 percent of the routers down, every test route was recovered.

### Slide 5 – Live demo
> Now let me show you the dashboard.

Switch to the browser (`streamlit run app/streamlit_app.py`, http://localhost:8501) and do these steps:

| Step | Click | Say |
|---|---|---|
| 1 | Stay on **Network Overview** | "This is the network overview. There are 10,000 routers and 19,800 connections, and the status is healthy. Each small square on the map is one router." |
| 2 | Sidebar **Find Best Route**, then the **AI Pathfinding** tab | "The start is the top left corner, and the destination is the bottom right corner. I click Find Best Route. A* finds a route with a cost of 348. The blue line on the map is the route." |
| 3 | **Failure Recovery** tab, then **Simulate Failure** | "Now I open Failure Recovery, and I fail a router in the middle of the route. The program finds a new route right away. The cost goes from 348 to 349." |
| 4 | Scroll down to the maps | "On the map, the green line goes around the failed router, which is marked with a red X. The zoomed view on the right shows the detour up close." |
| 5 | Scroll up, **Restore Network** | "When I click Restore Network, every router comes back online, and the network is healthy again." |
| 6 | **Algorithm Comparison** tab, then **Run Comparison** | "Finally, Algorithm Comparison runs both algorithms on the same nine routes. The cost is the same every time, and A* explores fewer routers, except on the corner to corner routes." |

### Slide 6 – What I found
> To sum up. My simulator works on a network of 10,000 routers. A* and Dijkstra always found the same cheapest route, and A* usually searched much less. Failures are found and routed around automatically, and 169 automated tests check that everything works. I learned that a heuristic can be safe but still weak, so it is important to measure instead of guessing. Thank you for listening. I am happy to answer any questions.

## Record your own version (with your voice)

**Option A: PowerPoint records it for you.** This is the easiest way.
1. Open your slides and go to **Slide Show → Record**. Older versions call it "Record Slide Show".
2. Click **Record**, read each slide's notes (shown on screen), and press → to move on. On slide 5, either describe the screenshot or stop recording, record the live demo separately (step 3 of Option B), and add it later.
3. When you're done, go to **File → Export → Create a Video**, choose **Full HD (1080p)** and "Use Recorded Timings and Narrations", then **Create Video**.

**Option B: record the whole screen, slides and live demo together.**
1. Start the dashboard and open http://localhost:8501. Click once through Find Best Route → Simulate Failure → Restore Network to warm it up, then press F5.
2. Open the slides in Slide Show mode.
3. Press **Windows + Alt + R** (Xbox Game Bar) to start recording, with the microphone on. Or use the Snipping Tool's record button (**Windows + Shift + R**). Present normally, using **Alt + Tab** to switch to the browser for the demo.
4. Press **Windows + Alt + R** again to stop. Videos are saved in `Videos\Captures`.

Tips: use a quiet room, keep the microphone close, and watch the recording once to check the text is readable. Keep the video on a USB drive or cloud storage rather than in git.
