# SC::NET_RUNNER - Web Scraper & AI Analyzer

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.x-black?style=flat-square&logo=flask&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-4.x-green?style=flat-square&logo=selenium&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple?style=flat-square&logo=bootstrap&logoColor=white)

**SC::NET_RUNNER** is a Flask-based web application designed for scraping website content and performing AI-powered analysis using Google's Gemini model via user prompts. It features a distinct cyberpunk-themed user interface with dark/light modes and user authentication.

## Core Features

*   **Web Scraping:** Enter a target URL to scrape its content using Selenium WebDriver.
*   **Content Cleaning:** Basic removal of scripts, styles, navigation, and common boilerplate text from scraped HTML.
*   **AI Analysis via Prompt:** Provide a natural language prompt to instruct the Google Gemini AI model on how to analyze or structure the cleaned website content.
*   **Table Generation & Display:** AI can be prompted to generate HTML tables (`<table id='analysis-table'>...</table>`), which are then rendered using DataTables for sorting, filtering, and responsiveness.
*   **Raw Text Display:** Non-tabular AI results are displayed in a preformatted text block.
*   **Result Actions:**
    *   Copy analysis output (table data or raw text) to the clipboard.
    *   Export table data to CSV format.
*   **User Authentication:** Secure login system with password hashing.
*   **Role-Based Access:** Differentiates between 'user' and 'admin' roles.
*   **Admin User Creation:** Admins can create new user accounts via a dedicated interface.
*   **Cyberpunk Theming:** Custom CSS implementing a cyberpunk aesthetic with:
    *   Dark and Light themes.
    *   Color palettes featuring Red, Cyan, and Yellow accents.
    *   Animated/glitching background matrix effects.
    *   Custom fonts (Orbitron, Teko, Roboto Mono).
*   **Background Music Player:** Persistent audio controls for background music.
*   **Interactive Tour:** Guided tour for new users using Shepherd.js.
*   **Session Management:** Remembers scraped content, analysis results, and last inputs within a user session.

## Technology Stack

*   **Backend:** Python 3.9+, Flask
*   **Database:** SQLAlchemy (with SQLite as default, configurable)
*   **Authentication:** Werkzeug (password hashing)
*   **Web Scraping:** Selenium WebDriver
*   **HTML Parsing:** BeautifulSoup4
*   **AI Model:** Google Generative AI SDK (Gemini 1.5 Flash/Pro)
*   **Frontend:** HTML5, CSS3, JavaScript
*   **CSS Framework:** Bootstrap 5.3
*   **JS Libraries:** jQuery 3.7, DataTables, Shepherd.js
*   **WSGI Server (Example):** Waitress (or Gunicorn/uWSGI for production)

## Setup and Installation

**Prerequisites:**

*   Python 3.9 or higher
*   `pip` (Python package installer)
*   Google Chrome browser installed
*   ChromeDriver compatible with your installed Chrome version. (Selenium Manager *might* handle this automatically, but manual placement in PATH or specifying the path might be needed).
*   A Google Gemini API Key.

**Steps:**

1.  **Clone the Repository:**
    ```bash
    git clone <your-repository-url>
    cd <repository-directory>
    ```

2.  **Create and Activate a Virtual Environment:**
    ```bash
    # Windows
    python -m venv venv
    .\venv\Scripts\activate

    # macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    *(Ensure `requirements.txt` is up-to-date with all necessary packages like Flask, Flask-SQLAlchemy, Werkzeug, selenium, beautifulsoup4, google-generativeai, python-dotenv etc.)*

4.  **Configuration (Environment Variables):**
    Create a `.env` file in the root project directory:
    ```dotenv
    # .env
    SECRET_KEY='your_very_secret_random_key_here' # Replace with a strong random string for Flask sessions
    GEMINI_API_KEY='YOUR_GOOGLE_GEMINI_API_KEY' # Replace with your actual Gemini API Key
    # Optional: Define database URI if not using default SQLite
    # DATABASE_URI='postgresql://user:password@host:port/database'
    ```
    *   **Important:** Add `.env` to your `.gitignore` file to avoid committing secrets.

5.  **Initialize the Database:**
    Open a terminal in your project directory (with the virtual environment activated) and run the Flask shell:
    ```bash
    flask shell
    ```
    Inside the shell, import the `db` object and create the tables:
    ```python
    >>> from app import db, create_app # Assuming your main Flask app instance is created in app.py
    >>> app = create_app()
    >>> app.app_context().push()
    >>> db.create_all()
    >>> exit()
    ```

6.  **Create Initial Admin User (Recommended):**
    Since public registration is removed, you'll likely need an initial admin user. You can create one via the Flask shell:
    ```bash
    flask shell
    ```
    Inside the shell:
    ```python
    >>> from app import db, create_app
    >>> from modules.models import User # Import the User model
    >>> app = create_app()
    >>> app.app_context().push()
    # Replace 'admin_username' and 'strong_password'
    >>> admin_user = User(username='admin_username', role='admin')
    >>> admin_user.set_password('strong_password')
    >>> db.session.add(admin_user)
    >>> db.session.commit()
    >>> print("Admin user created!")
    >>> exit()
    ```

7.  **Run the Application:**
    ```bash
    flask run
    ```
    Or use a production-ready server like Waitress:
    ```bash
    pip install waitress
    waitress-serve --host 0.0.0.0 --port 5000 app:app # Assuming your Flask instance is 'app' in 'app.py'
    ```
    Access the application in your browser, usually at `http://127.0.0.1:5000`.

## Usage

1.  **Login:** Access the application and log in using the credentials created (e.g., the admin user).
2.  **Navigate:** Go to the "Interface" page (`/scraping/scrape`).
3.  **Scrape:** Enter a valid URL (including `http://` or `https://`) into the "Target Network Address" field and click "Initiate Scraping Sequence". Wait for the process to complete.
4.  **Analyze:** Once scraping is successful, the "Extraction Directive (Prompt)" field will be enabled. Enter your prompt detailing how you want the AI to process the cleaned content (e.g., "Generate an HTML table with id='analysis-table' listing all product names and prices", "Summarize the main points in a paragraph").
5.  **Execute:** Click "Execute Analysis Protocol".
6.  **View Results:** The analysis output will appear below. If a table was successfully generated, it will be interactive. Otherwise, raw text will be shown.
7.  **Interact:** Use the "Copy Output" or "Export CSV" (for tables) buttons as needed.
8.  **Clear:** Use the "Purge Cache" button to clear the session's URL, prompt, content, and results.
9.  **Admin:** If logged in as an admin, use the "Admin" dropdown to access the "Create User" page.




## Project Structure

```plaintext
/SC_NET_RUNNER/                      <-- Your Project Root Directory
|
|-- app.py                          # Main Flask application setup and creation
|-- requirements.txt                # Python dependencies
|-- .env                            # Environment variables (SECRET_KEY, GEMINI_API_KEY) - *.gitignore* this!
|-- .gitignore                      # Specifies intentionally untracked files that Git should ignore
|
|-- modules/                        # Application blueprints and core logic
|   |-- __init__.py                 # Makes 'modules' a Python package
|   |-- auth.py                     # Handles user authentication, registration (admin), logout
|   |-- scraping.py                 # Handles web scraping, analysis triggering, results display
|   |-- parsing.py                  # Contains logic for interacting with Google Gemini API
|   |-- models.py                   # Defines database models (e.g., User) using SQLAlchemy
|   |-- api.py                      # (Optional) Blueprint for potential RESTful API endpoints
|
|-- static/                         # Static assets served directly by the web server
|   |-- css/                        # (Optional) Additional custom CSS files
|   |-- js/                         # (Optional) Additional custom JavaScript files
|   |-- images/                     # Image assets (e.g., team photos)
|   |-- music/                      # Audio files (e.g., background.mp3)
|
|-- templates/                      # Jinja2 HTML templates
|   |-- base.html                   # Master layout template (navbar, footer, base styles/scripts)
|   |-- login.html                  # User login page
|   |-- home.html                   # Logged-in user dashboard/home page
|   |-- scrape.html                 # Main scraping and analysis interface page
|   |-- about_us.html               # Team/About page
|   |-- admin_create_user.html      # Admin page for creating new users
|   |-- ... (any other HTML files)
|
|-- instance/                       # Instance folder (often gitignored)
|   |-- database.db                 # Default location for the SQLite database file
|
|-- venv/                           # Python virtual environment directory (should be *.gitignore*d)
|   |-- ... (virtual environment files)

```




## Capstone Project Context & Future Work

This project serves as a demonstration of web application development, web scraping techniques, and integration with a third-party AI service (Google Gemini).

**Disclaimer:** As currently implemented, the "analysis" component relies heavily on the capabilities of the external Gemini LLM based on user prompts. While this showcases API integration, it does **not** currently incorporate the implementation of specific Data Science algorithms or models (e.g., from Scikit-learn, NLTK, spaCy, Statsmodels) directly within the application's backend logic using libraries typically taught in a DS curriculum.

**Potential Future Enhancements (to align closer with DS Capstone requirements):**

*   **Implement Backend DS Algorithms:** Add options and backend logic to perform analysis using libraries like Pandas (for data manipulation), Scikit-learn (for classification, clustering), NLTK/spaCy (for sentiment analysis, topic modeling, NER), and Statsmodels.
*   **Structured Data Extraction:** Implement more robust methods (regex, targeted parsing, specialized prompts) to extract structured data from scraped content before analysis.
*   **Data Visualization:** Integrate plotting libraries (Matplotlib, Seaborn, Chart.js) to visualize analysis results.
*   **Advanced Preprocessing:** Incorporate more sophisticated text cleaning and preprocessing steps.
*   **Model Evaluation:** If implementing ML models, display appropriate evaluation metrics.
*   **Task-Specific Modules:** Develop specialized analysis modules for common tasks (e.g., sentiment scoring, keyword extraction) rather than relying solely on open-ended prompts.
