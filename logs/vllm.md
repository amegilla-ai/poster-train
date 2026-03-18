(APIServer pid=116) INFO 03-03 21:33:56 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 81.6 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 36.7%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:06 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 79.2 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 37.0%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:16 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 72.0 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 37.4%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:26 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 74.4 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 37.7%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:36 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 74.4 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 38.0%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%

~/vllm/spark-vllm-docker/launch-cluster.sh --solo exec vllm serve QuantTrio/Qwen3-VL-32B-Instruct-AWQ \
  --quantization awq_marlin \
  --gpu-memory-utilization 0.85 \
  --max-model-len 7168 \
  --max-num-seqs 40 \
  --max-num-batched-tokens 98304 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --trust-remote-code \
  --dtype bfloat16 \
  --attention-backend flashinfer \
  --uvicorn-log-level info

MAX_PARALLEL_REQUESTS = 24   

✅ Screenshot from 2026-03-01 12-00-21.png: processed in 342.02s
💾 41/146 (43.24 s/img)  ↓ Resizing 1343×1028 → 1024×783
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
✅ service-pnp-ppmsca-42100-42106r.png: processed in 316.33s

  ↓ Resizing 1028×1297 → 797×1006
  ↓ Resizing 1028×1797 → 677×1184
  ↓ Resizing 1217×1028 → 974×823
  ↓ Resizing 1028×1545 → 730×1098

✅ Screenshot from 2026-03-01 11-50-18.png: processed in 362.88s
💾 1/146 (362.88 s/img)  ↓ Resizing 1028×1663 → 704×1139

✅ service-pnp-cph-3g10000-3g10000-3g10000-3g10041r.png: processed in 417.95s
💾 2/146 (208.99 s/img)  ↓ Resizing 1028×1462 → 751×1068

✅ service-pnp-cph-3g00000-3g09000-3g09500-3g09571r.png: processed in 442.40s
💾 3/146 (147.47 s/img)
✅ tin.png: processed in 455.35s
💾 4/146 (113.84 s/img)
✅ marshallplan.png: processed in 482.19s
💾 5/146 (96.45 s/img)
✅ Screenshot from 2026-03-01 11-44-24.png: processed in 495.64s
💾 6/146 (82.61 s/img)
✅ cows.png: processed in 510.70s
💾 7/146 (72.96 s/img)  ↓ Resizing 1028×1486 → 745×1077

✅ freedomofexpression.png: processed in 522.62s
💾 8/146 (65.33 s/img)
✅ hockneytate.png: processed in 533.73s
💾 9/146 (59.31 s/img)
✅ grampians.png: processed in 570.85s
💾 10/146 (57.08 s/img)  ↓ Resizing 1028×1459 → 752×1067

✅ Screenshot from 2026-03-01 11-37-47.png: processed in 583.92s
💾 11/146 (53.08 s/img)
✅ Screenshot from 2026-03-01 11-38-10.png: processed in 602.88s
💾 12/146 (50.24 s/img)
✅ 20._Szárnyas_Fifi.png: processed in 602.86s
💾 13/146 (46.38 s/img)
✅ Screenshot from 2026-03-01 11-51-30.png: processed in 260.00s
💾 14/146 (51.10 s/img)
✅ service-pnp-ppmsca-53800-53844r.png: processed in 340.23s
💾 15/146 (52.18 s/img)
✅ solidarity.png: processed in 339.38s
💾 16/146 (53.13 s/img)  ↓ Resizing 1028×2335 → 594×1350

✅ Screenshot from 2026-03-01 11-59-39.png: processed in 313.84s
💾 17/146 (53.93 s/img)
✅ Screenshot from 2026-03-01 11-45-05.png: processed in 451.93s
💾 18/146 (54.76 s/img)
✅ wines.png: processed in 406.37s
💾 19/146 (53.12 s/img)
✅ service-pnp-cph-3g00000-3g09000-3g09600-3g09663r.png: processed in 309.51s
💾 20/146 (51.24 s/img)
✅ landrights.png: processed in 1069.37s
💾 21/146 (50.92 s/img)
✅ robinhood.png: processed in 500.44s
💾 22/146 (49.29 s/img)
✅ Screenshot from 2026-03-01 12-00-28.png: processed in 1100.91s
💾 23/146 (47.87 s/img)
✅ the_comedy_man.png: processed in 1101.50s
💾 24/146 (45.90 s/img)
✅ Screenshot from 2026-03-01 12-04-36.png: processed in 337.43s
💾 25/146 (44.80 s/img)
✅ Screenshot from 2026-03-01 11-44-42.png: processed in 1130.53s
💾 26/146 (43.49 s/img)
✅ aboriginal-2.png: processed in 1186.44s
💾 27/146 (43.94 s/img)  ↓ Resizing 1028×1781 → 680×1179

✅ mustard-1899.png: processed in 370.89s
💾 28/146 (43.61 s/img)
✅ insurance.png: processed in 373.54s
💾 29/146 (48.22 s/img)
✅ service-pnp-cph-3g00000-3g09000-3g09700-3g09729r.png: processed in 209.62s
💾 30/146 (47.69 s/img)
✅ tiwi.png: processed in 388.67s
💾 31/146 (47.03 s/img)
✅ Screenshot from 2026-03-01 11-35-27.png: processed in 485.93s
💾 32/146 (45.99 s/img)
✅ books.png: processed in 406.57s
💾 33/146 (45.70 s/img)
✅ vanda.png: processed in 1175.64s
💾 34/146 (45.25 s/img)
✅ Screenshot from 2026-03-01 11-55-31.png: processed in 447.09s
💾 35/146 (44.23 s/img)
✅ Screenshot from 2026-03-01 11-35-50.png: processed in 438.21s
💾 36/146 (43.58 s/img)
✅ service-pnp-cph-3g10000-3g10000-3g10000-3g10021r.png: processed in 498.23s
💾 37/146 (43.74 s/img)
✅ usl23903.png: processed in 1169.48s
💾 38/146 (43.47 s/img)  ↓ Resizing 1028×1560 → 727×1103

✅ exhibition-1920.png: processed in 1713.43s
💾 39/146 (43.93 s/img)  ↓ Resizing 1028×1548 → 730×1099

✅ salt-1927.png: processed in 555.45s
💾 40/146 (43.55 s/img)
✅ Screenshot from 2026-03-01 12-00-21.png: processed in 342.02s
💾 41/146 (43.24 s/img)  ↓ Resizing 1343×1028 → 1024×783

❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

✅ service-pnp-ppmsca-42100-42106r.png: processed in 316.33s
💾 42/146 (44.88 s/img)  ↓ Resizing 1028×1386 → 771×1040

✅ pool.png: processed in 538.15s
💾 43/146 (45.04 s/img)  ↓ Resizing 1414×1028 → 1050×763

✅ Screenshot from 2026-03-01 11-54-49.png: processed in 448.20s
💾 44/146 (45.37 s/img)
✅ Screenshot from 2026-03-01 12-03-35.png: processed in 473.15s
💾 45/146 (44.70 s/img)  ↓ Resizing 1028×1571 → 724×1107

✅ harp.png: processed in 330.09s
💾 46/146 (45.04 s/img)
✅ musketeers.png: processed in 458.43s
💾 47/146 (44.19 s/img)
✅ Screenshot from 2026-02-19 14-43-45.png: processed in 1090.31s
💾 48/146 (43.74 s/img)
✅ stopthewar.png: processed in 1700.92s
💾 49/146 (43.24 s/img)
✅ railway.png: processed in 350.87s
💾 50/146 (43.08 s/img)
✅ iwantout.png: processed in 301.95s
💾 51/146 (42.88 s/img)
✅ roy-1963.png: processed in 418.89s
💾 52/146 (42.14 s/img)
✅ service-pnp-cph-3g00000-3g09000-3g09600-3g09661r.png: processed in 422.38s
💾 53/146 (42.04 s/img)
✅ stiller-1908.png: processed in 330.33s
💾 54/146 (41.98 s/img)  ↓ Resizing 1028×1561 → 727×1104

✅ Screenshot from 2026-03-01 12-00-40.png: processed in 477.27s
💾 55/146 (41.44 s/img)  ↓ Resizing 1028×1591 → 720×1114

❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

✅ Screenshot from 2026-03-01 11-54-41.png: processed in 532.61s
💾 56/146 (41.72 s/img)
❌ Worker failed: Request timed out.

✅ favory.png: processed in 586.57s
💾 57/146 (41.96 s/img)
✅ preggers.png: processed in 424.53s
💾 58/146 (42.00 s/img)  ↓ Resizing 1028×3074 → 518×1549

✅ arp.png: processed in 383.65s
💾 59/146 (41.62 s/img)
✅ aboriginal-3.png: processed in 468.29s
💾 60/146 (41.08 s/img)
✅ fair.png: processed in 504.90s
💾 61/146 (42.32 s/img)
✅ service-pnp-cph-3b50000-3b52000-3b52600-3b52633r.png: processed in 440.33s
💾 62/146 (42.38 s/img)
✅ violins.png: processed in 539.95s
💾 63/146 (41.90 s/img)
✅ Screenshot from 2026-03-01 11-32-21.png: processed in 340.60s
💾 64/146 (41.82 s/img)
✅ coop.png: processed in 1185.52s
💾 65/146 (41.44 s/img)
✅ Screenshot from 2026-03-01 11-50-11.png: processed in 320.66s
💾 66/146 (40.82 s/img)
❌ Worker failed: Request timed out.

✅ vd-girl.png: processed in 478.58s
💾 67/146 (40.98 s/img)
✅ oz-poster-1.png: processed in 526.55s
💾 68/146 (40.51 s/img)
✅ service-pnp-ppmsca-55600-55685r.png: processed in 576.00s
💾 69/146 (40.11 s/img)
✅ austellung-1902.png: processed in 444.18s
💾 70/146 (41.15 s/img)
❌ Worker failed: Request timed out.

✅ Screenshot from 2026-03-01 12-06-18.png: processed in 553.59s
💾 71/146 (41.48 s/img)
✅ Screenshot from 2026-03-01 12-04-24.png: processed in 281.18s
💾 72/146 (41.32 s/img)
✅ sydney.png: processed in 365.56s
💾 73/146 (41.00 s/img)
✅ Screenshot from 2026-03-01 11-48-09.png: processed in 372.70s
💾 74/146 (40.71 s/img)  ↓ Resizing 1028×1555 → 728×1101

✅ service-pnp-cph-3b50000-3b53000-3b53000-3b53043r.png: processed in 576.25s
💾 75/146 (40.43 s/img)
✅ Screenshot from 2026-03-01 11-34-40.png: processed in 349.51s
💾 76/146 (40.05 s/img)  ↓ Resizing 959×1885 → 639×1256

✅ Screenshot from 2026-03-01 11-59-28.png: processed in 340.72s
💾 77/146 (39.74 s/img)
✅ Screenshot from 2026-03-01 11-59-14.png: processed in 329.39s
💾 78/146 (39.54 s/img)  ↓ Resizing 1028×1405 → 766×1047

✅ Screenshot from 2026-03-01 11-38-33.png: processed in 524.64s
💾 79/146 (39.32 s/img)
✅ Screenshot from 2026-03-01 11-35-13.png: processed in 361.35s
💾 80/146 (38.84 s/img)  ↓ Resizing 1028×1562 → 726×1104

✅ Screenshot from 2026-03-01 11-45-17.png: processed in 553.86s
💾 81/146 (39.88 s/img)
✅ Screenshot from 2026-03-01 11-35-38.png: processed in 376.50s
💾 82/146 (39.72 s/img)
❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

✅ steelnation.png: processed in 287.57s
💾 83/146 (39.99 s/img)  ↓ Resizing 1452×1028 → 1064×753

✅ 107.png: processed in 295.79s
💾 84/146 (39.95 s/img)
✅ aboriginal.png: processed in 380.08s
💾 85/146 (39.68 s/img)
✅ Screenshot from 2026-03-01 11-49-47.png: processed in 278.68s
💾 86/146 (39.36 s/img)
✅ planes-1927.png: processed in 368.56s
💾 87/146 (39.22 s/img)
✅ nuclear.png: processed in 1105.53s
💾 88/146 (38.98 s/img)
❌ Worker failed: Request timed out.

✅ mental.png: processed in 528.96s
💾 89/146 (39.37 s/img)  ↓ Resizing 1028×1589 → 720×1113

✅ oats-1910.png: processed in 1802.46s
💾 90/146 (39.07 s/img)
✅ 05.png: processed in 287.47s
💾 91/146 (38.95 s/img)
✅ art-1933.png: processed in 546.61s
💾 92/146 (38.68 s/img)
✅ Screenshot from 2026-03-01 11-50-26.png: processed in 340.84s
💾 93/146 (38.40 s/img)
✅ bovril-1920.png: processed in 498.53s
💾 94/146 (38.11 s/img)
✅ energy.png: processed in 400.11s
💾 95/146 (38.53 s/img)  ↓ Resizing 1028×1493 → 743×1079

✅ Africana_(2).png: processed in 384.13s
💾 96/146 (38.96 s/img)
✅ service-pnp-ppmsca-12300-12381r.png: processed in 323.91s
💾 97/146 (38.70 s/img)
✅ kongo.png: processed in 1648.02s
💾 98/146 (38.44 s/img)
✅ nazis.png: processed in 511.05s
💾 99/146 (38.23 s/img)
✅ easttimor.png: processed in 408.77s
💾 100/146 (38.21 s/img)  ↓ Resizing 1028×1451 → 754×1064

✅ surfclub.png: processed in 446.71s
💾 101/146 (37.94 s/img)
✅ whipsnade-zoo-1932.png: processed in 526.44s
💾 102/146 (37.71 s/img)
✅ Screenshot from 2026-03-01 11-52-22.png: processed in 339.25s
💾 103/146 (37.43 s/img)  ↓ Resizing 1028×1511 → 739×1086

✅ fishsecretes.png: processed in 425.35s
💾 104/146 (37.78 s/img)  ↓ Resizing 1360×1028 → 1030×778

✅ Screenshot from 2026-03-01 11-51-19.png: processed in 475.40s
💾 105/146 (37.43 s/img)  ↓ Resizing 1028×1582 → 722×1111

❌ Worker failed: Request timed out.
  ↓ Resizing 1028×1591 → 720×1114

✅ Screenshot from 2026-03-01 11-58-17.png: processed in 393.47s
💾 106/146 (37.51 s/img)  ↓ Resizing 1028×1705 → 695×1153

✅ Screenshot from 2026-03-01 11-58-30.png: processed in 405.49s
💾 107/146 (37.17 s/img)
✅ Screenshot from 2026-03-01 12-02-55.png: processed in 507.61s
💾 108/146 (37.65 s/img)  ↓ Resizing 1028×1475 → 748×1073

❌ Worker failed: Request timed out.

❌ Worker failed: Request timed out.

✅ picasso.png: processed in 1175.36s
💾 109/146 (37.80 s/img)
✅ cocteau.png: processed in 385.38s
💾 110/146 (37.63 s/img)
✅ planes-1927 (2).png: processed in 515.15s
💾 111/146 (37.61 s/img)
✅ whitechapel-1956.png: processed in 333.70s
💾 112/146 (37.40 s/img)
✅ wonderland.png: processed in 1118.25s
💾 113/146 (37.39 s/img)
✅ polish.png: processed in 419.45s
💾 114/146 (37.20 s/img)
✅ flea-1908.png: processed in 322.65s
💾 115/146 (36.97 s/img)
✅ service-pnp-cph-3g10000-3g10000-3g10100-3g10135r.png: processed in 1796.75s
💾 116/146 (36.74 s/img)
✅ marco-polo-1910.png: processed in 216.36s
💾 117/146 (36.61 s/img)
✅ hofmeister-1975.png: processed in 356.70s
💾 118/146 (36.33 s/img)
✅ aboriginalart.png: processed in 524.22s
💾 119/146 (36.06 s/img)
✅ service-pnp-cph-3g00000-3g09000-3g09700-3g09728r.png: processed in 326.86s
💾 120/146 (35.86 s/img)
✅ kettle-1978.png: processed in 453.59s
💾 121/146 (36.61 s/img)
✅ firebug.png: processed in 589.99s
💾 122/146 (36.36 s/img)
✅ Screenshot from 2026-03-01 11-44-54.png: processed in 957.31s
💾 123/146 (36.60 s/img)
✅ indian-protest.png: processed in 549.15s
💾 124/146 (36.33 s/img)
✅ Screenshot from 2026-03-01 11-48-16.png: processed in 1156.64s
💾 125/146 (36.24 s/img)
✅ jairplane.png: processed in 1650.47s
💾 126/146 (36.01 s/img)
❌ Worker failed: Request timed out.

✅ Screenshot from 2026-03-01 11-57-58.png: processed in 861.21s
💾 127/146 (36.95 s/img)
✅ Screenshot from 2026-03-01 11-49-56.png: processed in 1583.14s
💾 128/146 (41.59 s/img)
✅ Screenshot from 2026-03-01 11-48-30.png: processed in 1706.34s
💾 129/146 (42.56 s/img)
🎉 Done: 146 files in 5490.8s (37.61 s/img)

❌ Failed (16):
  Screenshot from 2026-03-01 11-48-35.png
  kaspar.png
  2024NV8361.png
  Screenshot from 2026-03-01 11-37-39.png
  Screenshot from 2026-03-01 11-58-08.png
  arnot.png
  Screenshot from 2026-03-01 11-51-37.png
  yokoo-1965.png
  tojo.png
  Screenshot from 2026-03-01 11-44-32.png
  Screenshot from 2026-03-01 11-52-40.png
  FLW-1931.png
  turtles.png
  savefuel.png
  Screenshot from 2026-03-01 11-45-30.png
  sewing.png


  