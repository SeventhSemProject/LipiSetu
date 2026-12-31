# e1_gap

Development set: machine-translated questions and machine-romanized queries. For choosing settings only. These are not benchmark results.

| system | form | needs | dev | score | gap | ci_low | ci_high | p | p_holm |
|---|---|---|---|---|---|---|---|---|---|
| bm25-raw | rom_itrans | 200 | 0.5384 | 0.041 | 0.4974 | 0.4328 | 0.5603 | 0.0001 | 0.0012 |
| bm25-raw | rom_uroman | 200 | 0.5384 | 0.0425 | 0.4959 | 0.4311 | 0.5592 | 0.0001 | 0.0012 |
| bm25-raw | rom_noisy | 200 | 0.5384 | 0.0397 | 0.4987 | 0.4345 | 0.5613 | 0.0001 | 0.0012 |
| bm25-stem | rom_itrans | 200 | 0.6699 | 0.041 | 0.6289 | 0.569 | 0.6864 | 0.0001 | 0.0012 |
| bm25-stem | rom_uroman | 200 | 0.6699 | 0.0425 | 0.6274 | 0.5679 | 0.6847 | 0.0001 | 0.0012 |
| bm25-stem | rom_noisy | 200 | 0.6699 | 0.0397 | 0.6302 | 0.5704 | 0.6873 | 0.0001 | 0.0012 |
| bm25-char4 | rom_itrans | 200 | 0.6894 | 0.0331 | 0.6563 | 0.5971 | 0.7149 | 0.0001 | 0.0012 |
| bm25-char4 | rom_uroman | 200 | 0.6894 | 0.0393 | 0.6501 | 0.5909 | 0.7089 | 0.0001 | 0.0012 |
| bm25-char4 | rom_noisy | 200 | 0.6894 | 0.0386 | 0.6508 | 0.5917 | 0.7096 | 0.0001 | 0.0012 |
| e5-small | rom_itrans | 200 | 0.6682 | 0.0196 | 0.6486 | 0.5935 | 0.7032 | 0.0001 | 0.0012 |
| e5-small | rom_uroman | 200 | 0.6682 | 0.0185 | 0.6497 | 0.5942 | 0.7042 | 0.0001 | 0.0012 |
| e5-small | rom_noisy | 200 | 0.6682 | 0.0386 | 0.6296 | 0.5724 | 0.6857 | 0.0001 | 0.0012 |
