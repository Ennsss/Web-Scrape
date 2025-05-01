# modules/scraping.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from urllib.parse import urlparse
from modules.parsing import parse_with_gemini
from bs4 import BeautifulSoup, Tag
import re
import time
import traceback
import html
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, WebDriverException

# Import decorators from auth blueprint
from modules.auth import login_required, admin_required # Import admin_required if needed here

scraping_bp = Blueprint('scraping', __name__, url_prefix='/scraping')

# --- Selenium Scraping Function (Unchanged) ---
def local_scrape_website(website):
    print(f"--- local_scrape_website ---")
    print(f"Attempting to scrape: {website}")

    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = None
    html_content = ""
    service = None

    try:
        try:
            print("[DEBUG] Attempting to initialize WebDriver Service...")
            service = Service()
            print("[DEBUG] WebDriver Service initialized successfully.")
        except Exception as service_err:
            print(f"[ERROR] FAILED TO INITIALIZE WebDriver Service: {service_err}")
            traceback.print_exc()
            raise WebDriverException("WebDriver Service Error: Could not start ChromeDriver.")

        try:
            print("[DEBUG] Attempting to initialize webdriver.Chrome...")
            driver = webdriver.Chrome(service=service, options=options)
            print("[DEBUG] webdriver.Chrome initialized successfully.")
        except WebDriverException as driver_err:
            print(f"[ERROR] FAILED TO INITIALIZE webdriver.Chrome: {driver_err}")
            traceback.print_exc()
            raise WebDriverException("WebDriver Error: ChromeDriver executable or Chrome browser not found.")
        except Exception as driver_err:
            print(f"[ERROR] FAILED TO INITIALIZE webdriver.Chrome (General Exception): {driver_err}")
            traceback.print_exc()
            raise WebDriverException(f"Failed to initialize webdriver.Chrome: {driver_err}")

        print(f"[DEBUG] Navigating to {website}...")
        driver.get(website)
        print("[DEBUG] Navigation complete.")

        wait_time_out = 15  # Timeout in seconds
        wait = WebDriverWait(driver, wait_time_out)
        print(f"[DEBUG] Waiting up to {wait_time_out}s for body tag presence...")
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        print("[DEBUG] Body tag found.")

        print("[DEBUG] Getting page source...")
        html_content = driver.page_source
        print(f"[DEBUG] Page source retrieved (length: {len(html_content)}).")

        if not html_content or "<title>Just a moment...</title>" in html_content or \
           "Checking if the site connection is secure" in html_content or \
           "enable JavaScript" in html_content.lower():
             print("[WARN] Potential Cloudflare challenge or empty source detected.")

    except TimeoutException:
        print(f"[ERROR] Timed out after {wait_time_out} seconds waiting for elements on {website}.")
        traceback.print_exc()
        raise TimeoutException(f"Scraping timed out waiting for page content on {website}.")
    except WebDriverException as e:
        print(f"[ERROR] WebDriverException occurred: {e}")
        traceback.print_exc()
        raise e
    except Exception as e:
        print(f"[ERROR] An unexpected error occurred during Selenium interaction: {e}")
        traceback.print_exc()
        raise Exception(f"Scraping failed with an unexpected error: {e}")
    finally:
        if driver:
            print("[DEBUG] Quitting WebDriver...")
            try:
                driver.quit()
                print("[DEBUG] WebDriver quit successfully.")
            except Exception as quit_err:
                print(f"[WARN] Error while quitting WebDriver: {quit_err}")
        print(f"--- end local_scrape_website ---")

    return html_content

# --- HTML Extraction Function (Unchanged) ---
def extract_body_content(html_content):
    if not html_content:
        print("[DEBUG] Warning: HTML content is empty in extract_body_content.")
        return ""
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        body = soup.body
        if not body:
            print("[DEBUG] Warning: No <body> tag found. Returning full HTML.")
            return html_content
        return str(body)
    except Exception as e:
        print(f"[ERROR] Error parsing HTML: {e}")
        traceback.print_exc()
        return html_content

# --- HTML Cleaning Function (Unchanged) ---
def clean_body_content(body_content):
    if not body_content:
        print("[DEBUG] Warning: Body content is empty in clean_body_content.")
        return ""
    try:
        soup = BeautifulSoup(body_content, "html.parser")
        elements_to_remove = ["script", "style", "header", "footer", "nav", "aside", "form", "button",
                              "input", "select", "textarea", "label", "iframe", "noscript", "svg",
                              "canvas", "meta", "link", "img", "figure", "video", "audio", "picture", "source"]
        for tag_name in elements_to_remove:
            for element in soup.find_all(tag_name):
                element.decompose()
        text = soup.get_text(separator="\n", strip=True)
        patterns_to_remove = [
            re.compile(r"Verifying you are human.*?proceeding\.", re.IGNORECASE | re.DOTALL),
            re.compile(r"Checking if the site connection is secure.*?(Enable JavaScript and cookies to continue)?", re.IGNORECASE | re.DOTALL),
            re.compile(r"needs to review the security of your connection", re.IGNORECASE | re.DOTALL),
            re.compile(r"Why do I have to complete a CAPTCHA?", re.IGNORECASE | re.DOTALL),
            re.compile(r"Completing the CAPTCHA proves you are a human", re.IGNORECASE | re.DOTALL),
            re.compile(r"Cloudflare Ray ID:.*?\n", re.IGNORECASE | re.DOTALL),
            re.compile(r"Performance & security by\s+Cloudflare", re.IGNORECASE | re.DOTALL),
            re.compile(r"Please stand by, while we are checking your browser", re.IGNORECASE | re.DOTALL),
            re.compile(r"Just a moment\.\.\.", re.IGNORECASE | re.DOTALL),
            re.compile(r"DDoS protection by", re.IGNORECASE | re.DOTALL),
            re.compile(r"We use cookies.*?learn more", re.IGNORECASE | re.DOTALL),
            re.compile(r"accept all cookies", re.IGNORECASE),
        ]
        cleaned = text
        for pattern in patterns_to_remove:
            cleaned = pattern.sub("", cleaned).strip()
        cleaned = re.sub(r'\n\s*\n+', '\n', cleaned)
        cleaned = cleaned.strip()
        print(f"[DEBUG] Cleaned content length: {len(cleaned)}")
        if not cleaned: print("[WARN] Content is empty after cleaning.")
        return cleaned
    except Exception as e:
        print(f"[ERROR] Error cleaning content: {e}")
        traceback.print_exc()
        return body_content

# --- Flask Routes ---
@scraping_bp.route('/home')
@login_required # Protect this route
def home():
    # Pass username explicitly to the template
    # Get username from session, which was stored during login
    username = session.get('username', 'User')
    return render_template('home.html', title="Home", username=username)

@scraping_bp.route('/scrape', methods=['GET', 'POST'])
@login_required # Protect this route
def scrape():
    print(f"[{request.method}] Accessed /scrape by user ID: {session.get('user_id')}")

    # Retrieve session state for consistent rendering
    analysis = session.get('analysis', '')
    cleaned_content = session.get('cleaned_content', '')
    is_analysis_table = session.get('is_analysis_table', False)
    last_url = session.get('last_url', '')
    last_prompt = session.get('last_prompt', '')

    if request.method == 'POST':
        print("--- Entered POST block ---")
        action = request.form.get("action")
        url_input = request.form.get("url", '').strip()
        parse_description = request.form.get("parse_description", '').strip()

        print(f"[POST] Action: {action}, URL: '{url_input}', Prompt: '{parse_description}'")
        session['last_url'] = url_input
        session['last_prompt'] = parse_description

        # --- Scrape Action ---
        if action == "scrape":
            print("[ROUTE] Processing scrape action...")
            session['cleaned_content'] = ''
            session['analysis'] = ''
            session['is_analysis_table'] = False
            if not url_input:
                flash("❌ URL is required.", "danger")
                return redirect(url_for('scraping.scrape'))

            parsed_url = urlparse(url_input)
            if not parsed_url.scheme and parsed_url.netloc:
                url_input = f"https://{url_input}"
                session['last_url'] = url_input
            elif not parsed_url.scheme or not parsed_url.netloc:
                flash("❌ Invalid URL format. Include http:// or https://", "danger")
                return redirect(url_for('scraping.scrape'))

            try:
                html_result = local_scrape_website(url_input)
                if not html_result:
                    flash("⚠️ Scraped content is empty.", "warning")
                    session['cleaned_content'] = ""
                else:
                    body_html = extract_body_content(html_result)
                    if not body_html:
                        flash("⚠️ Could not extract <body> content.", "warning")
                        session['cleaned_content'] = ""
                    else:
                        cleaned_result = clean_body_content(body_html)
                        session['cleaned_content'] = cleaned_result
                        if not cleaned_result:
                            flash("⚠️ Scraped, but no text found after cleaning.", "warning")
                        else:
                            flash("✅ Scraped & cleaned successfully.", "success")
                return redirect(url_for('scraping.scrape'))
            except TimeoutException as e:
                flash("❌ Scraping Failed: Timed out waiting for page content.", "danger")
                session['cleaned_content'] = ''; session['analysis'] = ''; session['is_analysis_table'] = False
                return redirect(url_for('scraping.scrape'))
            except WebDriverException as e:
                flash(f"❌ Scraping Failed: WebDriver Error - {e}", "danger")
                session['cleaned_content'] = ''; session['analysis'] = ''; session['is_analysis_table'] = False
                return redirect(url_for('scraping.scrape'))
            except Exception as e:
                flash(f"❌ Unexpected error during scraping: {e}", "danger")
                session['cleaned_content'] = ''; session['analysis'] = ''; session['is_analysis_table'] = False
                return redirect(url_for('scraping.scrape'))

        # --- Analyze Action ---
        elif action == "analyze":
            print("[ROUTE] Processing analyze action...")
            cleaned_content_from_session = session.get('cleaned_content', '')
            session['analysis'] = ''
            session['is_analysis_table'] = False

            if not parse_description:
                flash("❌ Analysis prompt is required.", "danger")
            elif not cleaned_content_from_session:
                flash("❌ No content available to analyze. Please scrape a URL first.", "danger")
            else:
                try:
                    # NOTE: Removed chunking logic as it wasn't used. Sending full content.
                    # If content is very large, chunking might be needed here.
                    dom_chunks = [cleaned_content_from_session]
                    print(f"[ROUTE] Analyzing content of length {len(cleaned_content_from_session)}...")
                    raw_analysis_html = parse_with_gemini(dom_chunks, parse_description)
                    analysis_result = raw_analysis_html  # Default raw result
                    is_table = False

                    # Process analysis result (check for errors, tables, etc. - logic unchanged)
                    if raw_analysis_html and not raw_analysis_html.strip().startswith(("<p>Error", "<p class='text-danger'>")):
                        try:
                            print("[DEBUG] Parsing Gemini HTML response with BeautifulSoup...")
                            soup = BeautifulSoup(raw_analysis_html, 'html.parser')
                            target_table = soup.find('table', id='analysis-table')

                            if target_table:
                                print("[DEBUG] Found table with id='analysis-table'. Validating/Fixing structure...")

                                def fix_table_structure(table, soup_obj):
                                    # Ensure <thead> exists
                                    if not table.find('thead'):
                                        new_thead = soup_obj.new_tag('thead')
                                        first_tr = table.find('tr') # Find the first row
                                        if first_tr:
                                            # Convert first row's tds to ths if necessary
                                            for td in first_tr.find_all('td'):
                                                th = soup_obj.new_tag('th')
                                                th.string = td.get_text(strip=True)
                                                for attr, value in td.attrs.items():
                                                     th[attr] = value
                                                td.replace_with(th)
                                            # Move the (now header) row into the thead
                                            new_thead.append(first_tr.extract())
                                            table.insert(0, new_thead) # Prepend thead
                                        else: # No rows at all, add empty thead
                                             table.insert(0, new_thead)
                                    # Ensure <tbody> exists and contains remaining rows
                                    if not table.find('tbody'):
                                        tbody = soup_obj.new_tag('tbody')
                                        # Find all rows NOT in the thead
                                        body_rows = [tr for tr in table.find_all('tr') if not tr.find_parent('thead')]
                                        for tr in body_rows:
                                            tbody.append(tr.extract())
                                        table.append(tbody) # Append tbody
                                    return table

                                target_table = fix_table_structure(target_table, soup)
                                has_thead = target_table.find('thead') is not None and target_table.find('thead').find('tr') is not None
                                has_tbody = target_table.find('tbody') is not None

                                if has_thead and has_tbody:
                                     print("[DEBUG] Table structure valid/fixed.")
                                     flash("✅ Analysis complete (formatted as table).", "success")
                                     # Ensure cells have content
                                     for cell in target_table.find_all(['th', 'td']):
                                         if not cell.get_text(strip=True):
                                             cell.string = "N/A" # Or " " if preferred
                                else:
                                     print("[WARN] Table structure could not be fully fixed/validated.")
                                     flash("⚠️ Analysis complete, but the generated table structure might be incomplete.", "warning")

                                analysis_result = str(target_table)
                                is_table = True
                            else:
                                # No specific table found, use raw result
                                print("[DEBUG] No table with id='analysis-table' found. Using raw output.")
                                analysis_result = raw_analysis_html.strip()
                                is_table = False
                                if "<table" in raw_analysis_html.lower():
                                    flash("✅ Analysis complete (result contains HTML, maybe a table without the specific ID).", "warning")
                                else:
                                    flash("✅ Analysis complete (non-tabular result).", "success")

                        except Exception as parse_err:
                            print(f"[ERROR] BeautifulSoup Parsing/validation failed: {parse_err}")
                            traceback.print_exc()
                            analysis_result = raw_analysis_html.strip() # Fallback to raw
                            is_table = False
                            flash("⚠️ Analysis complete, but failed to process the generated HTML structure.", "warning")
                    else:
                         # AI returned an error or empty response
                         print("[WARN] Raw analysis was empty or contained an error message.")
                         analysis_result = raw_analysis_html # Display the error/empty string
                         is_table = False
                         if not raw_analysis_html:
                             flash("⚠️ Analysis returned no result.", "warning")
                         # Error message is likely already in raw_analysis_html as a <p> tag

                    session['analysis'] = analysis_result
                    session['is_analysis_table'] = is_table
                    print(f"[ROUTE] Analysis stored. Is table: {is_table}. Content length: {len(analysis_result)}")

                except Exception as e:
                    print(f"[ROUTE ERROR] Exception during analysis phase: {e}")
                    traceback.print_exc()
                    # Ensure error message is HTML safe
                    error_msg = f"<p class='text-danger'><strong>Analysis Error:</strong> {html.escape(str(e))}</p>"
                    flash(f"❌ Analysis failed: {html.escape(str(e))}", "danger") # Flash user-friendly message
                    session['analysis'] = error_msg
                    session['is_analysis_table'] = False

            return redirect(url_for('scraping.scrape'))
        else:
            flash("Invalid action specified.", "warning")
            return redirect(url_for('scraping.scrape'))

    # --- GET Request ---
    print(f"[GET] Rendering scrape.html for user ID: {session.get('user_id')}. is_analysis_table: {is_analysis_table}, analysis length: {len(analysis)}")
    return render_template('scrape.html',
                           cleaned_content=cleaned_content,
                           analysis=analysis,
                           is_analysis_table=is_analysis_table,
                           last_url=last_url,
                           last_prompt=last_prompt,
                           title="Scrape")

@scraping_bp.route('/clear', methods=['GET'])
@login_required # Protect this route
def clear():
    # Clear only scraping-related session data
    session.pop('cleaned_content', None)
    session.pop('analysis', None)
    session.pop('is_analysis_table', None)
    session.pop('last_url', None)
    session.pop('last_prompt', None)
    flash("✅ Scraping session cleared.", "success")
    return redirect(url_for('scraping.scrape'))

@scraping_bp.route('/about')
@login_required # Protect this route
def about_us():
    return render_template('about_us.html', title="About Us")