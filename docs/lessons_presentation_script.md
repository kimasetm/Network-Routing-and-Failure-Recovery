# Lessons presentation: script and full video

This goes with **`docs/lessons_presentation.pptx`**: 7 slides about the project, a short website walkthrough, a summary of the main problems I met while building it, and what I learned. Each slide's speaker notes contain the same words as below.

**Example video:** `media/lessons_presentation_video.mp4` (5 min 19 s), with subtitles in `media/lessons_presentation_video.srt`. It contains the narrated slides with a real screen recording of the website in the middle. The voice is the Windows text-to-speech voice. The video is kept on this computer only (`media/` is in `.gitignore`).

## Order and timing

| Part | Content | Starts at |
|---|---|---|
| 1 | Slide 1: Title | 0:00 |
| 2 | Slide 2: The project in one slide | 0:16 |
| 3 | Slide 3: How I built it | 0:51 |
| 4 | Slide 4: Website walkthrough (intro) | 1:24 |
| 5 | Website walkthrough (dashboard) | 1:39 |
| 6 | Slide 5: Problems I met, and what I did | 3:29 |
| 7 | Slide 6: What I learned | 4:23 |
| 8 | Slide 7: Summary and next steps | 4:52 |

## What to say

### Slide 1: Title
> Hi everyone. My project is an AI-powered network routing and failure recovery simulator. I will show what it does, walk you through the website, and then share the problems I ran into and what I learned.

### Slide 2: The project in one slide
> The program builds a network of 10,000 routers and 19,800 links, and each link has a cost from 1 to 5. A* Search finds the cheapest route. I compared it with Dijkstra on nine routes. Both always found the same cost, but A* explored only 43 percent as many routers. When something fails, a new route is found automatically. Corner to corner went from a cost of 348 to 349.

### Slide 3: How I built it
> I built it in small steps, with one branch and one pull request per feature: A* Search, the Dijkstra comparison, failure recovery, the dashboard, and testing. GitHub Actions tested every pull request before it was merged. Every change followed the same path: a feature branch, a pull request, the GitHub tests, the dev branch, and finally the main branch. In total, 10 pull requests were merged.

### Slide 4: Website walkthrough (intro)
> Now let me show you the website. I will show the network overview, the route settings and presets, and the three types of failure, and how the program recovers from each one.

### Website walkthrough
Switch to the dashboard (`streamlit run app/streamlit_app.py`, http://localhost:8501) and go through these steps:

1. Network Overview.
   > Here is the dashboard. It is a 100 by 100 grid with 10,000 routers. The overview shows the network numbers and its status, and the map shows every router as one small square.
2. Route settings and presets: choose **Centre to corner**, click Find Best Route on the AI Pathfinding tab, then **Corner to corner**.
   > On the left, the Route settings choose the start, the destination, and the algorithm. A preset fills them in for you. Centre to corner costs 173, and A* explored only 4,324 routers, less than half the network. Corner to corner, the longest route, costs 348, with 200 hops. The blue line is the route.
3. Failure Recovery tab: **Router** failure on the current route, click Simulate Failure, scroll to the maps.
   > Now the Failure Recovery tab. There are three failure types: Router, Connection, and Random routers. I fail the router in the middle of the route, and click Simulate Failure. The cost goes from 348 to 349. The red X is the failed router, and the green line is the new route.
4. Restore Network, choose **Connection**, click Simulate Failure.
   > After a restore, a Connection failure cuts just one link. Again a new route is found, with a cost of 349, and 198 hops.
5. Restore Network, choose **Random routers** (200 routers, seed 1), click Simulate Failure.
   > Random routers fails many routers at once. Even with 200 routers down, a route is still found, with a cost of 351, and the status says Degraded.
6. Restore Network, go back to Network Overview.
   > Restore Network brings everything back, and the status is Healthy again. Now back to the slides, and the problems I ran into.

### Slide 5: Problems I met, and what I did
> Here are the main problems I ran into, and what I did about them. First, A* and Dijkstra sometimes found different paths with the same cost, which broke a test, so the tests now accept any cheapest path. Second, A* was not always faster, and the timings were noisy, so I used a warm-up run and the median time, and reported the results honestly. Third, drawing 10,000 routers was far too slow, so the map is drawn as one picture. Fourth, the GitHub tests failed on Python 3.11, so they now run on Python 3.12 to 3.14. And fifth, my laptop ran out of disk space and memory, so I freed up space and closed other programs.

### Slide 6: What I learned
> So what did I learn? A safe guess can still be weak, so measure instead of assuming. A problem can have more than one correct answer. Automated tests find real bugs, and my 169 tests caught many. A large network needs a different design. Small pull requests kept the main branch safe. And a fixed seed makes every result repeatable.

### Slide 7: Summary and next steps
> To finish. The simulator works on 10,000 routers, recovers from failures automatically, and passes 169 automated tests. Next, I would like to try real network maps and faster replanning, such as D star Lite. The simulator meets every goal of the project. Thank you for listening.
