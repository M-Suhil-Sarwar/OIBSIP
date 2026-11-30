import io
import os
import threading
import tkinter as tk
from collections import OrderedDict
from datetime import datetime

import requests
from dotenv import load_dotenv
from PIL import Image, ImageTk


# ============================================================
# MIDNIGHT SKY - WEATHER APP
# OASIS INFOBYTE | PYTHON PROGRAMMING TRACK
# ============================================================

load_dotenv()
API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()

BASE_URL = "https://api.openweathermap.org/data/2.5"
ICON_URL = "https://openweathermap.org/img/wn/{}@2x.png"
TIMEOUT = 10

# Modern dark palette
BG = "#080D1B"
SURFACE = "#10182B"
CARD = "#131F36"
CARD_ALT = "#0D172B"
BORDER = "#243451"
TEXT = "#F4F7FF"
MUTED = "#91A2C7"
SUBTLE = "#65799F"
PURPLE = "#8B6CFF"
PURPLE_HOVER = "#A18BFF"
CYAN = "#35E0D0"
BLUE = "#4EA5FF"
RED = "#FF6685"
GREEN = "#42D6A4"
FONT = "Segoe UI"


class WeatherError(Exception):
    """An error that can be displayed safely inside the application."""


# ------------------------------------------------------------
# API FUNCTIONS
# ------------------------------------------------------------

def api_get(endpoint, params):
    if not API_KEY:
        raise WeatherError(
            "API key is missing. Add OPENWEATHER_API_KEY to your .env file."
        )

    request_params = dict(params)
    request_params.update({"appid": API_KEY, "units": "metric"})

    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint}",
            params=request_params,
            timeout=TIMEOUT
        )
    except requests.exceptions.Timeout:
        raise WeatherError("The request timed out. Please try again.")
    except requests.exceptions.ConnectionError:
        raise WeatherError("No internet connection. Check your network.")
    except requests.exceptions.RequestException:
        raise WeatherError("Network error. Please try again.")

    if response.status_code == 401:
        raise WeatherError(
            "Invalid API key. A new OpenWeatherMap key may take some time to activate."
        )
    if response.status_code == 404:
        raise WeatherError("City not found. Check the spelling and try again.")
    if response.status_code == 429:
        raise WeatherError("Too many requests. Please wait and try again.")
    if response.status_code != 200:
        raise WeatherError(f"Weather service error ({response.status_code}).")

    try:
        return response.json()
    except ValueError:
        raise WeatherError("The weather service returned an invalid response.")


def fetch_weather(city):
    city = city.strip()
    if not city:
        raise WeatherError("Please enter a city name.")

    if city.replace(" ", "").isdigit():
        query = {"zip": city}
    else:
        query = {"q": city}

    current = api_get("weather", query)
    forecast = api_get("forecast", {"id": current["id"]})
    return current, forecast


def fetch_icon(code):
    try:
        response = requests.get(
            ICON_URL.format(code),
            timeout=TIMEOUT
        )
        response.raise_for_status()
        return Image.open(io.BytesIO(response.content)).convert("RGBA")
    except (requests.exceptions.RequestException, OSError):
        return None


def detect_city_by_ip():
    try:
        response = requests.get("https://ipinfo.io/json", timeout=TIMEOUT)
        response.raise_for_status()
        return response.json().get("city", "")
    except (requests.exceptions.RequestException, ValueError):
        return ""


def to_f(celsius):
    return celsius * 9 / 5 + 32


def daily_summary(forecast):
    """Group the 3-hour forecast into up to five daily summaries."""
    days = OrderedDict()

    for item in forecast.get("list", []):
        date = item["dt_txt"][:10]
        days.setdefault(date, []).append(item)

    summaries = []
    for date, items in days.items():
        low = min(item["main"]["temp_min"] for item in items)
        high = max(item["main"]["temp_max"] for item in items)
        representative = min(
            items,
            key=lambda item: abs(int(item["dt_txt"][11:13]) - 12)
        )
        weather = representative["weather"][0]

        summaries.append((
            date,
            low,
            high,
            weather["icon"],
            weather["description"]
        ))

    return summaries[:5]


# ------------------------------------------------------------
# REUSABLE UI HELPERS
# ------------------------------------------------------------

def rounded_button(parent, text, command, bg=PURPLE, hover=PURPLE_HOVER,
                   fg="white", width=140, height=42):
    """A clean button with hover feedback."""
    button = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=hover,
        activeforeground=fg,
        relief="flat",
        bd=0,
        cursor="hand2",
        font=(FONT, 10, "bold"),
        padx=14,
        pady=9,
        width=max(1, int(width / 9)),
        highlightthickness=0
    )
    button.bind("<Enter>", lambda _event: button.config(bg=hover))
    button.bind("<Leave>", lambda _event: button.config(bg=bg))
    return button


def make_card(parent, title, subtitle=None):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0
    )
    card.pack(fill="x", padx=22, pady=9)

    heading = tk.Frame(card, bg=CARD)
    heading.pack(fill="x", padx=18, pady=(15, 9))

    tk.Label(
        heading,
        text=title,
        bg=CARD,
        fg=CYAN,
        font=(FONT, 10, "bold")
    ).pack(side="left")

    if subtitle:
        tk.Label(
            heading,
            text=subtitle,
            bg=CARD,
            fg=SUBTLE,
            font=(FONT, 8)
        ).pack(side="right")

    return card


# ------------------------------------------------------------
# MAIN APPLICATION
# ------------------------------------------------------------

class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Midnight Sky | Weather")
        self.geometry("1000x900+100+40")
        self.minsize(720, 650)
        self.configure(bg=BG)

        self.use_celsius = True
        self.current = None
        self.forecast = None
        self.icons = {}
        self.photos = []
        self.search_in_progress = False

        self._create_scrollable_area()
        self._build_widgets()

        self.after(400, self._auto_location)

    # --------------------------------------------------------
    # SCROLLABLE CONTENT
    # --------------------------------------------------------

    def _create_scrollable_area(self):
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            outer,
            bg=BG,
            highlightthickness=0,
            bd=0
        )
        self.scrollbar = tk.Scrollbar(
            outer,
            orient="vertical",
            command=self.canvas.yview,
            bg=SURFACE,
            troughcolor=BG,
            activebackground=PURPLE,
            relief="flat",
            bd=0,
            width=12
        )

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.content = tk.Frame(self.canvas, bg=BG)
        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content,
            anchor="nw"
        )

        self.content.bind("<Configure>", self._update_scroll_region)
        self.canvas.bind("<Configure>", self._resize_content)

        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _update_scroll_region(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize_content(self, event):
        self.canvas.itemconfigure(self.canvas_window, width=event.width)

    def _bind_mousewheel(self, _event=None):
        self.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, _event=None):
        self.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # --------------------------------------------------------
    # BUILD THE INTERFACE
    # --------------------------------------------------------

    def _build_widgets(self):
        # Header
        header = tk.Frame(self.content, bg=BG)
        header.pack(fill="x", padx=26, pady=(24, 12))

        brand_row = tk.Frame(header, bg=BG)
        brand_row.pack(fill="x")

        tk.Label(
            brand_row,
            text="✦  MIDNIGHT SKY",
            bg=BG,
            fg=CYAN,
            font=(FONT, 9, "bold")
        ).pack(side="left")

        tk.Label(
            brand_row,
            text="LIVE WEATHER DASHBOARD",
            bg=BG,
            fg=SUBTLE,
            font=(FONT, 8, "bold")
        ).pack(side="right")

        tk.Label(
            header,
            text="Weather, beautifully clear.",
            bg=BG,
            fg=TEXT,
            font=(FONT, 27, "bold")
        ).pack(anchor="w", pady=(15, 2))

        tk.Label(
            header,
            text="Real-time conditions and a five-day outlook for your city.",
            bg=BG,
            fg=MUTED,
            font=(FONT, 10)
        ).pack(anchor="w")

        # Search panel
        search_panel = tk.Frame(
            self.content,
            bg=SURFACE,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        search_panel.pack(fill="x", padx=22, pady=(10, 12))

        search_inner = tk.Frame(search_panel, bg=SURFACE)
        search_inner.pack(fill="x", padx=14, pady=14)

        self.city_entry = tk.Entry(
            search_inner,
            bg=CARD_ALT,
            fg=TEXT,
            insertbackground=CYAN,
            relief="flat",
            bd=0,
            font=(FONT, 12),
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=PURPLE
        )
        self.city_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=12,
            padx=(0, 10)
        )
        self.city_entry.insert(0, "Enter a city, e.g. Tehran")
        self.city_entry.bind("<FocusIn>", self._clear_placeholder)
        self.city_entry.bind("<Return>", lambda _event: self.on_search())

        self.search_button = rounded_button(
            search_inner,
            "Get Weather  →",
            self.on_search,
            width=150,
            height=44
        )
        self.search_button.pack(side="left", padx=(0, 8))

        self.unit_button = rounded_button(
            search_inner,
            "°C  /  °F",
            self.on_toggle,
            bg="#202D49",
            hover="#2B3D61",
            width=95,
            height=44
        )
        self.unit_button.pack(side="left")

        self.status = tk.Label(
            self.content,
            text="",
            bg=BG,
            fg=MUTED,
            font=(FONT, 9),
            wraplength=850,
            justify="left"
        )
        self.status.pack(anchor="w", padx=26, pady=(0, 5))

        # Current weather
        self.current_card = make_card(
            self.content,
            "CURRENT CONDITIONS",
            "RIGHT NOW"
        )

        current_body = tk.Frame(self.current_card, bg=CARD)
        current_body.pack(fill="x", padx=18, pady=(0, 16))

        self.icon_label = tk.Label(
            current_body,
            text="☁",
            bg=CARD,
            fg=CYAN,
            font=(FONT, 48)
        )
        self.icon_label.pack(side="left", padx=(5, 20))

        info = tk.Frame(current_body, bg=CARD)
        info.pack(side="left", fill="x", expand=True)

        self.city_label = tk.Label(
            info,
            text="Search for a city",
            bg=CARD,
            fg=TEXT,
            font=(FONT, 18, "bold")
        )
        self.city_label.pack(anchor="w")

        self.temp_label = tk.Label(
            info,
            text="--°",
            bg=CARD,
            fg=CYAN,
            font=(FONT, 35, "bold")
        )
        self.temp_label.pack(anchor="w")

        self.desc_label = tk.Label(
            info,
            text="Your weather overview will appear here",
            bg=CARD,
            fg=MUTED,
            font=(FONT, 10)
        )
        self.desc_label.pack(anchor="w", pady=(0, 8))

        self.details_label = tk.Label(
            self.current_card,
            text="Temperature  —     Humidity  —     Wind  —",
            bg=CARD,
            fg=MUTED,
            font=(FONT, 10),
            justify="left",
            anchor="w"
        )
        self.details_label.pack(fill="x", padx=20, pady=(0, 16))

        # Hourly forecast
        hourly_card = make_card(
            self.content,
            "NEXT 6 HOURS",
            "3-HOUR FORECAST"
        )
        self.hourly_frame = tk.Frame(hourly_card, bg=CARD)
        self.hourly_frame.pack(fill="x", padx=12, pady=(0, 14))

        # Daily forecast
        daily_card = make_card(
            self.content,
            "NEXT 5 DAYS",
            "DAILY OUTLOOK"
        )
        self.daily_frame = tk.Frame(daily_card, bg=CARD)
        self.daily_frame.pack(fill="x", padx=12, pady=(0, 14))

        # Footer
        footer = tk.Frame(self.content, bg=BG)
        footer.pack(fill="x", padx=26, pady=(10, 25))

        tk.Label(
            footer,
            text="MIDNIGHT SKY  •  OASIS INFOBYTE PYTHON INTERNSHIP",
            bg=BG,
            fg=SUBTLE,
            font=(FONT, 8, "bold")
        ).pack()

        tk.Label(
            footer,
            text="Weather data provided by OpenWeatherMap",
            bg=BG,
            fg=SUBTLE,
            font=(FONT, 8)
        ).pack(pady=(4, 0))

    def _clear_placeholder(self, _event=None):
        if self.city_entry.get() == "Enter a city, e.g. Tehran":
            self.city_entry.delete(0, tk.END)

    # --------------------------------------------------------
    # STATUS AND IMAGE HELPERS
    # --------------------------------------------------------

    def _show_error(self, message):
        self.status.config(text=f"⚠  {message}", fg=RED)
        self.search_in_progress = False
        self.search_button.config(text="Get Weather  →", state="normal")

    def _show_info(self, message):
        self.status.config(text=message, fg=MUTED)

    def _photo(self, pil_image, size):
        image = pil_image.resize((size, size), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(image)
        self.photos.append(photo)
        return photo

    def _temp(self, celsius):
        if self.use_celsius:
            return f"{celsius:.0f}°C"
        return f"{to_f(celsius):.0f}°F"

    def _temp_big(self, celsius):
        if self.use_celsius:
            return f"{celsius:.1f}°C"
        return f"{to_f(celsius):.1f}°F"

    # --------------------------------------------------------
    # LOCATION AND SEARCH
    # --------------------------------------------------------

    def _auto_location(self):
        self._show_info("Detecting your approximate location…")

        def worker():
            city = detect_city_by_ip()
            self.after(0, lambda: self._on_auto_done(city))

        threading.Thread(target=worker, daemon=True).start()

    def _on_auto_done(self, city):
        if city and self.winfo_exists():
            self.city_entry.delete(0, tk.END)
            self.city_entry.insert(0, city)
            self.on_search()
        else:
            self._show_info("Enter a city name above to see its weather.")

    def on_search(self):
        if self.search_in_progress:
            return

        city = self.city_entry.get().strip()
        if city == "Enter a city, e.g. Tehran":
            city = ""

        if not city:
            self._show_error("Please enter a city name.")
            return

        self.search_in_progress = True
        self.search_button.config(text="Loading…", state="disabled")
        self._show_info("Fetching live weather and forecast…")

        def worker():
            try:
                current, forecast = fetch_weather(city)

                codes = {current["weather"][0]["icon"]}
                for item in forecast.get("list", []):
                    codes.add(item["weather"][0]["icon"])

                icons = {}
                for code in codes:
                    icons[code] = fetch_icon(code)

                self.after(
                    0,
                    lambda: self._on_data(current, forecast, icons)
                )
            except WeatherError as error:
                self.after(0, lambda e=error: self._show_error(str(e)))
            except (KeyError, IndexError, TypeError, ValueError):
                self.after(
                    0,
                    lambda: self._show_error(
                        "Unexpected weather data. Please try another city."
                    )
                )
            except Exception:
                self.after(
                    0,
                    lambda: self._show_error(
                        "Something went wrong. Please try again."
                    )
                )

        threading.Thread(target=worker, daemon=True).start()

    def _on_data(self, current, forecast, icons):
        if not self.winfo_exists():
            return

        self.current = current
        self.forecast = forecast
        self.icons = icons
        self.search_in_progress = False
        self.search_button.config(text="Get Weather  →", state="normal")
        self._show_info("Weather updated successfully.")
        self._render()

    # --------------------------------------------------------
    # UNIT TOGGLE AND RENDERING
    # --------------------------------------------------------

    def on_toggle(self):
        self.use_celsius = not self.use_celsius
        self.unit_button.config(
            text="Showing °C" if self.use_celsius else "Showing °F"
        )
        if self.current and self.forecast:
            self._render()

    def _render(self):
        self.photos = []

        current = self.current
        temp = current["main"]["temp"]
        weather = current["weather"][0]
        country = current.get("sys", {}).get("country", "")

        self.city_label.config(
            text=f"{current.get('name', 'Unknown')}, {country}".strip(", ")
        )
        self.temp_label.config(text=self._temp_big(temp))
        self.desc_label.config(text=weather["description"].title())

        humidity = current["main"].get("humidity", "—")
        wind = current.get("wind", {}).get("speed", "—")

        self.details_label.config(
            text=(
                f"Temperature   {temp:.1f}°C / {to_f(temp):.1f}°F"
                f"       •       Humidity   {humidity}%"
                f"       •       Wind   {wind} m/s"
            )
        )

        icon = self.icons.get(weather["icon"])
        if icon:
            photo = self._photo(icon, 92)
            self.icon_label.config(image=photo, text="")
        else:
            self.icon_label.config(image="", text="☁")

        self._render_hourly()
        self._render_daily()
        self.after(100, self._update_scroll_region)

    def _render_hourly(self):
        for child in self.hourly_frame.winfo_children():
            child.destroy()

        forecast_items = self.forecast.get("list", [])[:2]

        if not forecast_items:
            tk.Label(
                self.hourly_frame,
                text="Hourly forecast is unavailable.",
                bg=CARD,
                fg=MUTED,
                font=(FONT, 9)
            ).pack(pady=12)
            return

        for item in forecast_items:
            box = tk.Frame(
                self.hourly_frame,
                bg=CARD_ALT,
                highlightbackground=BORDER,
                highlightthickness=1
            )
            box.pack(
                side="left",
                expand=True,
                fill="both",
                padx=5,
                pady=2
            )

            time_text = item["dt_txt"][11:16]
            tk.Label(
                box,
                text=time_text,
                bg=CARD_ALT,
                fg=MUTED,
                font=(FONT, 9, "bold")
            ).pack(pady=(12, 2))

            icon = self.icons.get(item["weather"][0]["icon"])
            if icon:
                tk.Label(
                    box,
                    image=self._photo(icon, 58),
                    bg=CARD_ALT
                ).pack(pady=1)
            else:
                tk.Label(
                    box,
                    text="☁",
                    bg=CARD_ALT,
                    fg=CYAN,
                    font=(FONT, 23)
                ).pack(pady=5)

            tk.Label(
                box,
                text=self._temp(item["main"]["temp"]),
                bg=CARD_ALT,
                fg=TEXT,
                font=(FONT, 14, "bold")
            ).pack()

            tk.Label(
                box,
                text=item["weather"][0]["description"].title(),
                bg=CARD_ALT,
                fg=MUTED,
                font=(FONT, 9)
            ).pack(pady=(2, 12))

    def _render_daily(self):
        for child in self.daily_frame.winfo_children():
            child.destroy()

        summaries = daily_summary(self.forecast)

        if not summaries:
            tk.Label(
                self.daily_frame,
                text="Daily forecast is unavailable.",
                bg=CARD,
                fg=MUTED,
                font=(FONT, 9)
            ).pack(pady=12)
            return

        for date, low, high, icon_code, description in summaries:
            box = tk.Frame(
                self.daily_frame,
                bg=CARD_ALT,
                highlightbackground=BORDER,
                highlightthickness=1
            )
            box.pack(
                side="left",
                expand=True,
                fill="both",
                padx=4,
                pady=2
            )

            day = datetime.strptime(date, "%Y-%m-%d").strftime("%a")
            date_text = datetime.strptime(date, "%Y-%m-%d").strftime("%d %b")

            tk.Label(
                box,
                text=day,
                bg=CARD_ALT,
                fg=TEXT,
                font=(FONT, 10, "bold")
            ).pack(pady=(10, 0))

            tk.Label(
                box,
                text=date_text,
                bg=CARD_ALT,
                fg=SUBTLE,
                font=(FONT, 8)
            ).pack()

            icon = self.icons.get(icon_code)
            if icon:
                tk.Label(
                    box,
                    image=self._photo(icon, 48),
                    bg=CARD_ALT
                ).pack(pady=1)
            else:
                tk.Label(
                    box,
                    text="☁",
                    bg=CARD_ALT,
                    fg=CYAN,
                    font=(FONT, 20)
                ).pack(pady=5)

            tk.Label(
                box,
                text=f"{self._temp(high)}",
                bg=CARD_ALT,
                fg=TEXT,
                font=(FONT, 10, "bold")
            ).pack()

            tk.Label(
                box,
                text=f"Low {self._temp(low)}",
                bg=CARD_ALT,
                fg=MUTED,
                font=(FONT, 8)
            ).pack(pady=(2, 0))

            tk.Label(
                box,
                text=description.title(),
                bg=CARD_ALT,
                fg=SUBTLE,
                font=(FONT, 8),
                wraplength=105
            ).pack(pady=(4, 10), padx=3)


if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()
