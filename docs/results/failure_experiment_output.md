Random router failures on 10,000 routers; 20 random routes per rate (start and destination >= 100 steps apart), seed 0
Python 3.14.5 on Windows 11; total 19.9 s

| Failure rate | Failed routers | Route hit | Recovered | No available route | Median cost increase % | A* median ms | Dijkstra median ms | A* median explored | Dijkstra median explored | A* = Dijkstra cost | Paths avoid failures | Recovered = still connected |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1% | 100 | 11 | 20 | 0 | 0.5 | 20.78 | 28.79 | 5603 | 8862 | True | True | True |
| 5% | 500 | 20 | 20 | 0 | 4.5 | 25.39 | 31.58 | 5257 | 8308 | True | True | True |
| 10% | 1000 | 20 | 20 | 0 | 7.5 | 19.7 | 27.22 | 5621 | 8084 | True | True | True |
| 20% | 2000 | 20 | 20 | 0 | 23.9 | 18.51 | 22.23 | 5190 | 6960 | True | True | True |
| 30% | 3000 | 20 | 19 | 1 | 46.7 | 19.04 | 19.93 | 4511 | 6212 | True | True | True |
| 40% | 4000 | 20 | 4 | 16 | 130.4 | 3.31 | 3.55 | 1353 | 1421 | True | True | True |
