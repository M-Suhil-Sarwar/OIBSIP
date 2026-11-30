# Basic Weather App (Advanced Tier)

**Oasis Infobyte Internship - Python Programming Track**

**Task 4: Basic Weather App**

**Intern:** Merajuddin Suhil Sarwar

## Description

A desktop weather application built with Python and tkinter. It fetches live data from the OpenWeatherMap API and shows current weather, a short-term forecast and a 5-day forecast.

## Features

- City name or ZIP code search
- Current temperature (°C and °F), humidity, weather description and wind speed
- Weather icons from OpenWeatherMap
- Forecast for the next 6 hours (two 3-hour steps)
- Forecast for the next 5 days
- Celsius / Fahrenheit toggle
- Automatic location detection by IP address (ipinfo.io, bonus)
- Errors shown inside the window: city not found, no internet, timeout, invalid API key, empty input

## Technologies Used

- Python 3.13
- tkinter
- requests
- Pillow
- python-dotenv
- OpenWeatherMap API (free tier)

## Setup

1. Open the project folder:

   ```
   cd Python-Task4-WeatherApp
   ```

2. Create and activate a virtual environment:

   ```
   py -3.13 -m venv venv
   venv\Scripts\activate
   ```

3. Install dependencies:

   ```
   pip install -r requirements.txt
   ```

4. Get a free API key at https://openweathermap.org (new keys can take up to 2 hours to activate).

5. Copy `.env.example` to a new file named `.env` and put your key inside:

   ```
   OPENWEATHER_API_KEY=your_real_key
   ```

6. Run the app:

   ```
   python weather_app.py
   ```

## Notes

- The free OpenWeatherMap plan provides forecasts in 3-hour steps, so "next 6 hours" is shown as two 3-hour steps.
- The `.env` file contains the private API key and is not uploaded to GitHub.
- The IP location feature sends the public IP to ipinfo.io to guess the city. No data is stored by this app.

## Screenshots

![Main window](screenshots/main_window.png)