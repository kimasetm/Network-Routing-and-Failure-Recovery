# Lessons presentation: script and full video

This goes with **`docs/lessons_presentation.pptx`**: 9 slides about the project, a full website walkthrough, the problems I met while building it, and what I learned. Each slide's speaker notes contain the same words as below.

**Example video:** `media/lessons_presentation_video.mp4` (14 min 7 s), with subtitles in `media/lessons_presentation_video.srt`. It contains the narrated slides with a real screen recording of the website in the middle. The voice is the Windows text-to-speech voice. The video is kept on this computer only (`media/` is in `.gitignore`).

## Order and timing

| Part | Content | Starts at |
|---|---|---|
| 1 | Slide 1: Title | 0:00 |
| 2 | Slide 2: The project in one slide | 0:21 |
| 3 | Slide 3: How I built it | 1:04 |
| 4 | Slide 4: Website walkthrough (intro) | 1:35 |
| 5 | Website walkthrough (dashboard) | 1:41 |
| 6 | Slide 5: Problems with the algorithms | 10:16 |
| 7 | Slide 6: Problems with the dashboard | 11:04 |
| 8 | Slide 7: Problems with testing and tools | 11:55 |
| 9 | Slide 8: What I learned | 12:53 |
| 10 | Slide 9: Summary and next steps | 13:38 |

If you present live, the walkthrough part can be shorter: show the presets, one failure of each type, and Restore Network.

## What to say

### Slide 1: Title
> Hi everyone. My project is an AI-powered network routing and failure recovery simulator. In this talk, I will quickly show what the project does, walk you through the website, and then talk about the problems I ran into while building it, and what I learned from them.

### Slide 2: The project in one slide
> Here is the project in one slide. The program builds a network of 10,000 routers and 19,800 links, and each link has a cost from 1 to 5. A* Search finds the cheapest route between two routers. I compared A* with Dijkstra's algorithm on nine routes. They always found the same cost, and A* explored only 43 percent as many routers. When a router or a link fails, the program finds a new route automatically. For example, the corner to corner route went from a cost of 348 to 349.

### Slide 3: How I built it
> I built the project in small steps. Each feature had its own branch and its own pull request: A* Search, the Dijkstra comparison, failure recovery, the dashboard, and then testing and documentation. Every pull request was tested automatically by GitHub Actions before it was merged into the dev branch. Finished work was then released to the main branch. In total, 10 pull requests were merged.

### Slide 4: Website walkthrough (intro)
> Now let me show you the website, and explain every part of it.

### Website walkthrough
Switch to the dashboard (`streamlit run app/streamlit_app.py`, http://localhost:8501) and go through:

1. **Network Overview:** network size, the six numbers, the map.
2. **Route settings:** the Preset route list, start and destination (row and column, 0 to 99), the algorithm (A\* or Dijkstra), Find Best Route.
3. **Presets** (A\*): Corner to corner, (0,0) to (99,99): cost 348, 200 hops, 9,997 routers explored. Centre to corner: 173, 100 hops, 4,324 explored. Straight across, (50,0) to (50,99): 245, 119 hops, 6,405 explored. Short hop, (50,50) to (53,54): 19, 7 hops, 47 explored.
4. **Dijkstra on Straight across:** same cost 245, but 9,571 routers explored and a different 117-hop path. Both are correct.
5. **Custom:** typing a row or column switches the preset to Custom.
6. **Failure Recovery, Router** (on current route): cost 348 to 349.
7. **Connection** (on current route): cost 348 to 349, 200 to 198 hops.
8. **Custom router** (50, 50), not on the route: no recalculation needed. For a custom connection, choose the link direction (Right or Down).
9. **Random routers** (200, seed 1): cost 348 to 351, status Degraded. Show the failure log, then Restore Network.

> Closing line: That is the whole dashboard. The Route settings choose the start, the destination, and the algorithm. The three failure types test one router, one link, or many routers at once. And Restore Network always brings everything back. Now let me go back to the slides, and talk about the problems I ran into while building it.

### Slide 5: Problems with the algorithms
> First, the algorithm problems. One test failed because there was more than one cheapest route. A* and Dijkstra found different paths with exactly the same cost, so I changed the test to accept any path with the minimum cost. Second, A* was not always faster. On the corner to corner routes, Dijkstra was faster, because the guess did not help much there. I reported this honestly instead of hiding it. Third, the timings jumped around from run to run, and the first run was always slower. So I added a warm-up run, I alternated which algorithm ran first, and I used the median time.

### Slide 6: Problems with the dashboard
> Next, the dashboard problems. Drawing 10,000 routers as separate dots and lines would make the page far too slow. So the full map is one picture, where each router is one small square, and the details are drawn only in a zoomed view. Another bug was that clicking a button jumped back to the first tab. I fixed it by keeping the layout above the tabs the same on every refresh. Some default settings were also wrong. The failure picker started on Custom, and the zoomed view did not show the failure. Now they start on the current route, and on the latest failure. Finally, the network seed setting was confusing, so I removed it, and the network always uses seed 42.

### Slide 7: Problems with testing and tools
> Third, testing and tool problems. The dashboard said 201 hops, but it was counting routers, not hops, so the real number was 200. The automatic tests on GitHub failed on Python 3.11, because NetworkX version 3.7 needs Python 3.12 or newer. Now the tests run on Python 3.12, 3.13 and 3.14. Under very heavy damage, with 40 percent of the routers down, the network splits into pieces, and only 4 of 20 routes could be recovered. In that case the program clearly says: no available route, instead of crashing. And my laptop ran out of disk space and memory, which stopped the dashboard, so I had to free up space and close other programs.

### Slide 8: What I learned
> So what did I learn? First, a heuristic must never guess too high, but a safe guess can still be weak, so measure instead of assuming. Second, a problem can have more than one correct answer, and tests must allow for that. Third, automated tests find real bugs. My 169 tests caught problems I would have missed. Fourth, a large network needs a different design, both for drawing and for speed. Fifth, small pull requests with automatic tests kept the main branch safe. And sixth, a fixed seed makes every result repeatable.

### Slide 9: Summary and next steps
> To finish. The simulator works on 10,000 routers, recovers from failures automatically, and is checked by 169 automated tests. In the future, I would like to try real internet network maps, stronger heuristics, and faster replanning methods such as D star Lite. Thank you for listening. I am happy to answer any questions.
