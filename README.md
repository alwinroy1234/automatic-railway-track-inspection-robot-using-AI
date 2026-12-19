\# Automatic Railway Track Inspection Robot Using AI



An embedded systems and computer vision-based railway track inspection robot integrating Arduino Uno and Raspberry Pi 5 for automated navigation, obstacle detection and railway track crack identification.





\## Rover Prototype



!\[Railway Inspection Robot](docs/rover-prototype.png)



\## Project Overview



This project was developed as part of our final-year B.Tech engineering project. The system combines microcontroller-based motor control, sensor interfacing, serial communication and AI-based image processing to automate railway track inspection.



\## Key Features



\- Ultrasonic sensor-based obstacle detection

\- PWM-based DC motor speed control

\- Arduino and Raspberry Pi serial communication

\- Automated camera triggering

\- YOLO-based railway track crack detection

\- GPS location logging

\- Flask-based web monitoring dashboard

\- Remote rover control



\## Hardware Components



| Component | Purpose |

|---|---|

| Arduino Uno | Sensor interfacing and motor control |

| Raspberry Pi 5 | Image processing and system integration |

| L298N Motor Driver | DC motor control |

| Ultrasonic Sensors | Distance measurement and obstacle detection |

| Camera Modules | Railway track image acquisition |

| NEO-6M GPS | Location tracking |

| DC Geared Motors | Rover movement |



\## Technical Skills and Technologies



\### Embedded Systems

\- Arduino C/C++

\- GPIO

\- PWM

\- UART serial communication

\- Sensor interfacing

\- Motor control



\### Software

\- Python

\- OpenCV

\- YOLO

\- Flask

\- HTML



\## System Architecture



The Arduino Uno handles ultrasonic sensor measurements and motor control.



The Raspberry Pi communicates with the Arduino through a serial interface and handles image acquisition, crack detection and inspection data processing.



The web dashboard provides an interface for monitoring inspection results and controlling the rover.



\## Repository Structure



&#x20;   Arduino/

&#x20;       RailwayRover/

&#x20;           RailwayRover.ino



&#x20;   RaspberryPi/

&#x20;       main.py

&#x20;       cord.py

&#x20;       best.pt



&#x20;   webdashboard/

&#x20;       app.py

&#x20;       templates/

&#x20;           index.html



&#x20;   docs/



\## Project Status



Academic proof-of-concept prototype.



Hardware-specific configuration is required for deployment. GPS fallback handling, serial communication reliability and shared data paths require further validation.



\## Development Note



This was a collaborative academic project developed using AI-assisted coding tools.



\## Future Improvements



\- Non-blocking firmware implementation

\- Improved sensor error handling

\- Robust serial communication protocol

\- Modular firmware architecture

\- Improved GPS error handling

\- Additional hardware and software testing





\## Circuit Diagram



!\[Circuit Diagram](docs/circuit-diagram.png)



\## System Flowchart



!\[System Flowchart](docs/system-flowchart.png)



\## Crack Detection Results



!\[Crack Detection Dashboard](docs/crack-detection.png)



\## GPS Monitoring Dashboard



!\[GPS Dashboard](docs/gps-dashboard.png)



Map-based visualization of inspection events.

Live GPS acquisition requires further validation.



