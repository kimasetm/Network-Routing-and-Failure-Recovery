# Lessons presentation: script and full video

This goes with **`docs/lessons_presentation.pptx`**: 7 slides about the project, a walkthrough of the website (including A* vs Dijkstra), a summary of the main problems I met while building it, and what I learned. Each slide's speaker notes contain the same words as below.

**Example video:** `media/lessons_presentation_video.mp4` (6 min 58 s), with subtitles in `media/lessons_presentation_video.srt`. It contains the narrated slides with a real screen recording of the website in the middle. The voice is the Windows text-to-speech voice. The video is kept on this computer only (`media/` is in `.gitignore`).

## Order and timing

| Part | Content | Starts at |
|---|---|---|
| 1 | Slide 1: Title | 0:00 |
| 2 | Slide 2: The project in one slide | 0:16 |
| 3 | Slide 3: How I built it | 0:45 |
| 4 | Slide 4: Website walkthrough (intro) | 1:01 |
| 5 | Website walkthrough (dashboard) | 1:05 |
| 6 | Slide 5: Problems I met, and what I did | 5:18 |
| 7 | Slide 6: What I learned | 6:05 |
| 8 | Slide 7: Summary and next steps | 6:35 |

## What to say

### Slide 1: Title
> Hi everyone. My project is an AI-powered network routing and failure recovery simulator. I will show what it does, walk you through the website, and then share the problems I ran into and what I learned.

### Slide 2: The project in one slide
> The program builds a network of 10,000 routers and 19,800 links, and each link has a cost from 1 to 5. A* Search finds the cheapest route. I compared it with Dijkstra on nine routes. Both always found the same cost, but A* explored only 43 percent as many routers. When something fails, a new route is found automatically.

### Slide 3: How I built it
> I built it in small steps, with one branch and one pull request per feature. GitHub Actions tested every pull request before it was merged. In total, 10 pull requests were merged.

### Slide 4: Website walkthrough (intro)
> Now let me show you the website.

### Website walkthrough
Switch to the dashboard (`streamlit run app/streamlit_app.py`, http://localhost:8501) and go through these steps:

1. **Network Overview** tab.
   > Here is the dashboard. At the top you see the network size: a 100 by 100 grid with 10,000 routers and 19,800 links. The Network Overview tab shows six numbers: total routers, connections, active routers, failed routers, failed connections, and the status, which is Healthy. The map shows every router as one small square.
2. **Route settings** panel: open the Preset route list, then close it.
   > On the left is the Route settings panel. It has four parts. First, the Preset route list, with five choices: Corner to corner, Centre to corner, Straight across, Short hop, and Custom. Second, the start and destination routers, each given as a row and a column from 0 to 99. Third, the algorithm, A* or Dijkstra. And last, the Find Best Route button.
3. Choose **Centre to corner**, click Find Best Route, open the **AI Pathfinding** tab; then **Corner to corner**.
   > I choose Centre to corner and click Find Best Route. The AI Pathfinding tab shows the result: the total cost, the number of hops, how many routers were explored, and the time it took. The cost is 173, and A* explored only 4,324 routers. Now Corner to corner, the longest route. The cost is 348 with 200 hops, and the blue line on the map is the route.
4. **A\* vs Dijkstra:** choose **Straight across** and find it with A\*, switch to **Dijkstra** and find it again, then switch back to A\*.
   > Now let me compare the two algorithms. I choose Straight across. With A*, the cost is 245, and it explored 6,405 routers. Now I switch to Dijkstra and find the same route. Dijkstra searches outwards evenly in every direction, with no guess about where the goal is. A* adds a guess, the distance left to the goal, so it searches towards the destination first. Dijkstra finds the same cost, 245, but it explored 9,571 routers, many more than A*. Its route has 117 hops instead of 119, a different path with exactly the same cost. Both are correct. I switch back to A*.
5. Choose **Corner to corner** and find it, open **Failure Recovery**, **Router** failure on the current route, Simulate Failure, scroll to the maps.
   > Now the Failure Recovery tab. I go back to the Corner to corner route. There are three failure types: Router, Connection, and Random routers. A router failure turns off one whole router and all its links. On current route lets me pick a router on the route, and Custom lets me type any row and column. I fail the router in the middle of the route and click Simulate Failure. The cost goes from 348 to 349. The red X is the failed router, and the green line is the new route around it.
6. Restore Network, choose **Connection**, Simulate Failure.
   > I click Restore Network, and choose Connection. A connection failure cuts only one link between two routers. Both routers keep working. Again a new route is found, with a cost of 349, and 198 hops.
7. Restore Network, choose **Random routers** (200 routers, seed 1), Simulate Failure.
   > I restore again, and choose Random routers. This fails many routers at once. The slider sets how many, from 10 to 2,000, and the seed decides which ones. With 200 routers down, a route is still found, with a cost of 351, and the status says Degraded.
8. Restore Network, show **Algorithm Comparison** and **Performance**, back to Network Overview.
   > Restore Network brings everything back, and the status is Healthy again. The Algorithm Comparison tab runs A* and Dijkstra side by side, and the Performance tab shows how long each step took. Now back to the slides.

### Slide 5: Problems I met, and what I did
> Here are the main problems I ran into. First, two paths had the same cheapest cost, which broke a test, so the tests now accept any cheapest path. Second, A* was not always faster, and the timings were noisy, so I used a warm-up run and the median time. Third, drawing 10,000 routers was far too slow, so the map is drawn as one picture. Fourth, the GitHub tests failed on Python 3.11, so they now run on Python 3.12 to 3.14. And fifth, my laptop ran out of disk space and memory, so I freed up space.

### Slide 6: What I learned
> So what did I learn? A safe guess can still be weak, so measure instead of assuming. A problem can have more than one correct answer. Automated tests find real bugs, and my 169 tests caught many. A large network needs a different design. Small pull requests kept the main branch safe. And a fixed seed makes every result repeatable.

### Slide 7: Summary and next steps
> To finish. The simulator works on 10,000 routers, recovers from failures automatically, and passes 169 automated tests. Next, I would like to try real network maps and faster replanning, such as D star Lite. Thank you for listening.
