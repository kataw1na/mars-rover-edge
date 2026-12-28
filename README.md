# Mars Rover Edge

![Go](https://img.shields.io/badge/Go-1.22+-00ADD8?style=flat&logo=go&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto-660066?style=flat&logo=eclipsemosquitto&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat)

A simulated Mars rover that checks its own sensor readings and sends only the anomalies to Earth.

Built in 24 hours at the TUA Astro Hackathon (March 2026) by a team of five. It took first place.

![Rover dashboard with live telemetry](docs/images/rover-dashboard.png)

## The idea

A signal from Mars takes between 3 and 22 minutes to reach Earth, and bandwidth is limited. If every reading had to be checked on Earth, the answer would come back too late to be useful.

So the rover decides on site. It produces 10 readings a second (temperature, methane, radiation), runs each one through three small models, and keeps the full stream local. Only readings marked as anomalies go to Earth. The demo uses an 18-second delay in place of the real one.

## How it works

```
sensor generator (Go, 10 Hz)
        │  HTTP
        ▼
anomaly detection (Python, Flask, scikit-learn)
        │  result
        ▼
MQTT publisher (Go) ──► Mosquitto
                          ├── rover/telemetry   every reading, no delay    ► dashboard.html
                          └── earth/alerts      anomalies only, 18 s later ► earth_dashboard.html
```

- If the ML service does not answer, the Go service logs the error, skips that reading and carries on.
- If the broker is down, the publisher keeps retrying in the background.
- Without a broker, both dashboards switch to simulated data, so you can open them on their own.

## Anomaly detection

Each model votes, and the votes are weighted:

```
score = 0.5 × Isolation Forest + 0.3 × Local Outlier Factor + 0.2 × Z-score
score > 0.5  →  anomaly
```

No model can raise an alarm alone. Isolation Forest has to agree with at least one of the other two.

Results on 20,000 simulated readings, 1,976 of them with one faulty sensor:

| | Faults caught | False alarms |
|---|---|---|
| Isolation Forest | 96.0% | 28 |
| Local Outlier Factor | 29.3% | 1,716 |
| Z-score | 93.5% | 0 |
| **Weighted vote** | **95.2%** | **13** |

The vote halves the false alarms of Isolation Forest and misses slightly more faults. Local Outlier Factor adds little on this data. You can repeat the measurement with `python evaluate.py`.

## Run it

You need Go 1.22+, Python 3.10+ and Docker.

```bash
git clone https://github.com/kataw1na/mars-rover-edge.git
cd mars-rover-edge

# MQTT broker
docker compose up -d

# Anomaly detection service
cd anomaly-ml-python
pip install -r requirements.txt
python train.py
python server.py
```

In a second terminal:

```bash
cd mars-rover-edge/edge-core-go
go run ./cmd
```

Then open `dashboard.html` and `earth_dashboard.html` in a browser.

![Earth dashboard showing delayed anomaly alerts](docs/images/earth-dashboard.png)

## Limits

- All sensor data is simulated. The ranges are inspired by Curiosity's instruments, but they are not recorded measurements, and the radiation values are higher than the real surface level.
- The generator injects large, single-sensor faults. Slow drift or several small faults at once are not covered.
- The rover diagnostics and ground station panels on the dashboards show made-up values.
- This is a student project with no connection to NASA or JPL.

## Team

Bahri Ayzabar, Sabri Gür, Mehmet Ali Dönmez, Yoldaş Çiçekli, Oğuzhan Işık

I'm Mehmet Ali. I worked on the overall structure and the rover dashboard, and fixed the signal timing on the Earth dashboard.
