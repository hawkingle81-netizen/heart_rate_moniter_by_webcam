# Webcam Heart Rate Monitor

**Lê Nguyên Bách** · Class 8.1 · WellSpring School · Science Fair 2026

Live demo: https://hawkingle81-netizen.github.io/heart_rate_moniter_by_webcam/

## Research question

Can an ordinary laptop or phone camera measure heart rate as accurately as a fingertip pulse oximeter, and which conditions make it fail?

## How it works (remote photoplethysmography, rPPG)

Each heartbeat pushes a little more blood into the face. Blood absorbs green light strongly, so the skin becomes very slightly darker in the green channel. The change is too small for the eye to see, but a camera can record it.

1. **Find the skin**: forehead and both cheeks.
2. **Three numbers per frame**: the average red, green and blue values of all skin pixels. 30 frames per second give a signal for each color.
3. **POS method** (Plane-Orthogonal-to-Skin, Wang et al., 2017): in each 1.6-second window, divide every color by its own average, then combine them so that changes in lighting brightness cancel out and the tiny color change caused by blood remains. This is much more stable than using the green color alone.
4. **Smooth** (7-frame moving average, twice): removes fast camera noise.
5. **Remove drift** (subtract a 1-second moving average): removes slow changes, so the wave oscillates around 0.
6. **Find peaks**: points above 0, higher than the left neighbour and not lower than the right one, at least 10 frames apart (a heart cannot beat faster than 180 bpm).
7. **Heart rate**: take the intervals between peaks, drop the ones far from the median, average the rest, and convert to beats per minute.

An FFT estimate is shown as a cross-check.

## Experiment

| Variable | Description |
|---|---|
| Independent | 5 conditions: good light & still · dark room · after exercise · talking & moving · sitting 1.5 m away |
| Dependent | Error = \|camera bpm − oximeter bpm\| |
| Controlled | Same device, same oximeter, 30-second recordings, same seat |
| Reference | Fingertip pulse oximeter |
| Hypothesis | Error ≤ 5 bpm in good light while still; larger in the dark, while moving, or far away |

5 conditions × 3 people = 15 measurements.

## Project files

| Path | Content |
|---|---|
| `index.html`, `tim_mach.js` | Web version (runs in the browser, no install) |
| `python/tim_mach.py` | Core algorithm: smoothing, drift removal, peak finding, bpm (plain Python lists and loops) |
| `python/xu_ly.py` | Face detection, skin regions, resampling to 30 fps, POS, FFT |
| `python/app_nhip_tim.py` | Desktop app with OpenCV window, recording experiment data |
| `python/thi_nghiem.py` | Summarizes the 5 conditions into a report and 2 charts |

## Run the Python version

```bash
cd python
python3 -m pip install -r requirements.txt
python3 app_nhip_tim.py
python3 app_nhip_tim.py --ten Bach --dieu-kien chuan   # record one experiment measurement
python3 thi_nghiem.py                                   # summarize results
```

Keys: **R** record 30 s · **M** switch method · **Q** quit.

## Note

This is a student research project, not a medical device. It must not be used for diagnosis.
