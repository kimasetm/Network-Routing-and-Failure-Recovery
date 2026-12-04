# Final presentation: script and video

This goes with **`docs/final_presentation.pptx`**: 7 slides in simple words, with a walkthrough of the website after slide 6. The whole talk takes about **6½ minutes**. Each slide's speaker notes contain the same words as below.

**Example video:** `media/final_presentation_video.mp4` (6 min 39 s), with subtitles in `media/final_presentation_video.srt`. It contains the narrated slides with a real screen recording of the website. The voice is the Windows text-to-speech voice. The video is kept on this computer only (`media/` is in `.gitignore`).

## Order and timing

| Part | Content | Starts at |
|---|---|---|
| 1 | Slide 1: Title | 0:00 |
| 2 | Slide 2: Problem and project objectives | 0:17 |
| 3 | Slide 3: Network topology | 0:49 |
| 4 | Slide 4: A* vs Dijkstra | 1:12 |
| 5 | Slide 5: Network failure recovery | 1:50 |
| 6 | Slide 6: Dashboard and live demo (intro) | 2:19 |
| 7 | Website walkthrough | 2:23 |
| 8 | Slide 7: Results, lessons learned and conclusion | 6:07 |

## What to say

### Slide 1: Title
> Hi everyone. My project is an AI-powered network routing and failure recovery simulator. It finds the cheapest route through a network of 10,000 routers, and when something breaks, it finds a new route automatically.

### Slide 2: Problem and project objectives
> The internet sends messages through many routers, and each one must find the cheapest path. When a router or cable breaks, traffic needs a new path, fast. In AI, this is a search problem: routers are places, links are moves, and delay is the cost. I had four goals: find routes with A*, compare A* with Dijkstra, recover from failures, and show everything in a website.

### Slide 3: Network topology
> Here is the network. It is a 100 by 100 grid, so it has 10,000 routers and 19,800 links. Each link has a cost from 1 to 5, which stands for delay. The network is built from a fixed seed, 42, so it is the same every time.

### Slide 4: A* vs Dijkstra
> A* chooses the next router using f equals g plus h. g is the cost so far, and h is a guess of the cost that is left. The guess is never too high, so A* always finds the cheapest route. Dijkstra is the same search with no guess. On nine test routes, both always found the same cost, but A* searched only 43 percent as many routers, and it was faster on 7 of the 9 routes. On corner to corner routes the guess barely helps, so Dijkstra was faster there.

### Slide 5: Network failure recovery
> When a router or link breaks, the program checks if the route used it. If it did, it finds a new route around it, and broken parts are never used. Here, router 49, 51 broke, and the cost only went from 348 to 349. If a router is completely cut off, the program says: no available route.

### Slide 6: Dashboard and live demo (intro)
> Now let me show you the website.

### Website walkthrough
Switch to the dashboard (`streamlit run app/streamlit_app.py`, http://localhost:8501) and go through these steps:

1. **Network Overview** tab.
   > Here is the dashboard. The top shows the network: 10,000 routers and 19,800 links. The Network Overview tab shows the totals and the status, which is Healthy, and the map shows every router as one small square.
2. **Route settings** panel: open the Preset route list, then close it.
   > On the left is the Route settings panel. It has four parts. First, the Preset route list, with five choices: Corner to corner, Centre to corner, Straight across, Short hop, and Custom. Second, the start and destination routers, each given as a row and a column from 0 to 99. Third, the algorithm, A* or Dijkstra. And last, the Find Best Route button.
3. Choose **Centre to corner**, click Find Best Route, open the **AI Pathfinding** tab; then **Corner to corner**.
   > I choose Centre to corner and click Find Best Route. The AI Pathfinding tab shows the result: the total cost, the number of hops, how many routers were explored, and the time it took. The cost is 173, and A* explored only 4,324 routers. Now Corner to corner, the longest route. The cost is 348 with 200 hops, and the blue line on the map is the route.
4. **A\* vs Dijkstra:** choose **Straight across** and find it with A\*, switch to **Dijkstra** and find it again, then switch back to A\*.
   > Now A* versus Dijkstra. I choose Straight across. A* finds a cost of 245, and explores 6,405 routers. Now I switch to Dijkstra and find the same route. Dijkstra searches evenly in every direction, with no guess. It finds the same cost, 245, but it explores 9,571 routers, many more than A*. Both answers are correct. I switch back to A*.
5. Choose **Corner to corner** and find it, open **Failure Recovery**, **Router** failure on the current route, Simulate Failure, scroll to the maps.
   > Now the Failure Recovery tab. I go back to the Corner to corner route. There are three failure types: Router, Connection, and Random routers. A router failure turns off one whole router and all its links. On current route lets me pick a router on the route, and Custom lets me type any row and column. I fail the router in the middle of the route and click Simulate Failure. The cost goes from 348 to 349. The red X is the failed router, and the green line is the new route around it.
6. Restore Network, choose **Connection**, Simulate Failure.
   > I click Restore Network, and choose Connection. A connection failure cuts only one link between two routers. Both routers keep working. Again a new route is found, with a cost of 349, and 198 hops.
7. Restore Network, choose **Random routers** (200 routers, seed 1), Simulate Failure.
   > I restore again, and choose Random routers. This fails many routers at once. The slider sets how many, from 10 to 2,000, and the seed decides which ones. With 200 routers down, a route is still found, with a cost of 351, and the status says Degraded.
8. Restore Network, show **Algorithm Comparison** and **Performance**, back to Network Overview.
   > Restore Network brings everything back. The Algorithm Comparison tab runs A* and Dijkstra side by side, and the Performance tab shows how long each step took. Now back to the slides.

### Slide 7: Results, lessons learned and conclusion
> To finish. All 169 automated tests pass. A* and Dijkstra always find the same cost, and A* usually searches much less. Failures are fixed automatically. I learned that a safe guess can still be weak, so measure instead of assuming, and that tests find real bugs. Next, I would like to try real networks and faster replanning. Thank you.
