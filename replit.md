# TaskPay Browser Automation - Earning Orchestrator

## Overview

"TaskPay Browser Automation" is a real-time system designed to automate task execution on TaskPay.ru for passive income generation. It uses browser-based automation with advanced anti-detection techniques and human behavior emulation. The system features a sophisticated Telegram bot for control and live monitoring, enabling real task execution, worker management, and WebSocket logging. The project aims to provide an autonomous, stealthy, efficient, and scalable earning solution. Recent updates include a full earning orchestrator with task collection and processing, enhanced UI, critical security improvements, and robust session management.

## User Preferences

- **Communication Style:** I prefer clear and concise explanations. Avoid overly technical jargon where simpler terms suffice.
- **Workflow:** I prefer an iterative development approach.
- **Interaction:** Ask before making major architectural changes or significant code refactors.
- **Monitoring:** I value real-time feedback and monitoring capabilities.
- **Reliability:** The system should prioritize stability and error handling to ensure continuous operation.
- **Security:** Security is paramount, especially concerning API keys and financial transactions.
- **No changes to `main_v6.py`, `main.py`, `demo.py`**: These files are considered entry points and should not be modified.
- **Do not make changes to the folder `telegram/web_panel`**: This folder contains the web dashboard UI, which is managed separately.

## System Architecture

The system is centered around a browser-based automation core designed to mimic human interaction and bypass anti-bot measures.

**UI/UX Decisions:**
- **Telegram Web App Dashboard:** Provides an integrated, real-time web panel within Telegram for monitoring, live metrics, and interactive control.
- **Button-based Telegram UI:** A user-friendly, button-driven Telegram bot serves as the primary control interface.
- **Color Schemes/Templates:** The web dashboard uses `Chart.js` for data visualization, promoting a clean and functional aesthetic.

**Technical Implementations:**
- **Browser Automation Layer:** Utilizes Stealth Playwright for anti-bot protection, session management, and human behavior emulation.
- **Platform Integration:** Dedicated modules handle task parsing and execution on TaskPay.
- **Worker System:** Manages autonomous browser workers and includes a 7-day account warmup agent.
- **Telegram Integration:** A comprehensive Telegram bot with Web App support, inline button handlers, and a FastAPI backend for the dashboard.
- **Monitoring & Safety:** Features a ban detection system, automatic screenshot logging, and an emergency stop mechanism.
- **Configuration:** Settings are managed through external configuration files.
- **Distributed Task Processing:** Employs Redis for a distributed task queue.
- **Checkpoint & Recovery:** An SQLite-based system ensures automatic recovery from failures.
- **Asynchronous Architecture:** Leverages `asyncio` for non-blocking operations.

**Feature Specifications:**
- **Real Task Execution:** Direct browser interaction for task performance.
- **Worker Control:** Start/Stop functionality for workers via Telegram.
- **Live Monitoring:** Real-time log updates and metrics via WebSocket.
- **Stealth Mode:** Advanced anti-bot measures including anti-fingerprinting.
- **Smart Warmup:** Gradual increase of account activity to prevent bans.
- **Security Hardening:** Encrypted secrets, rate limiting, audit logging, and 2FA support.
- **AI-Powered Modules:** Includes content generation (Gemini API), uniqueness checking, ML-optimization for strategy, income prediction, and multi-account rotation.

**System Design Choices:**
- **100% Browser-Based:** Relies exclusively on browser interaction, avoiding direct API calls.
- **Modular Architecture:** Clear separation of concerns for automation, platform integration, Telegram, monitoring, and configuration.
- **Containerization:** Designed for Docker compatibility.
- **Production-Ready Features:** Focuses on security, stability, monitoring (Prometheus), and deployment scripts.
- **Graceful Degradation:** The system can operate in various modes for resilience.

## External Dependencies

- **Python 3.11+**
- **Playwright:** Browser automation and anti-detection.
- **Telegram Bot API (aiogram):** Bot functionality and Web App integration.
- **FastAPI:** Telegram Web App dashboard backend.
- **Redis:** Distributed task queue.
- **Google Generative AI (Gemini API):** AI-powered content generation.
- **SQLite:** Checkpoint and recovery mechanisms.
- **Requests:** HTTP client.
- **PyYAML:** Configuration file parsing.
- **Pandas, NumPy, Scikit-learn:** For ML analytics.
- **Chart.js:** Data visualization in the web dashboard.
- **Prometheus:** Metrics collection and monitoring.