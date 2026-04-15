import time
import random
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import config
from notifier import Notifier
import os
import re

def main():
    notifier = Notifier()
    
    with sync_playwright() as p:
        # Launch browser with persistent context to save login session
        print("Launching browser...")
        # We use a user_data_dir to persist cookies/sessions
        browser = p.chromium.launch_persistent_context(
            user_data_dir=config.USER_DATA_DIR,
            headless=False, # Must be False to see what's happening and for manual login
            args=["--start-maximized"], # Start maximized
            no_viewport=True
        )
        
        page = browser.pages[0]
        
        print(f"Navigating to {config.WORKER_URL}")
        page.goto(config.WORKER_URL)
        
        # --- LOGIN CHECK ---
        # Check if we are redirected to login page or if "Log In" button exists
        if "sign_in" in page.url or page.get_by_text("Log In").count() > 0:
            print("Not logged in. Please log in manually in the browser window.")
            print("Waiting for you to log in...")
            
            # Wait until we are redirected to the projects page or user does it
            try:
                # Wait for specific element that appears only when logged in, e.g., "Transfer Funds" or "Work on projects"
                page.wait_for_url(f"**{config.WORKER_URL}**", timeout=300000) # 5 min timeout for manual login
                print("Login detected! Proceeding...")
            except PlaywrightTimeoutError:
                print("Login timed out. Exiting.")
                browser.close()
                return

        print("Successfully on Projects page.")
        
        # --- MAIN MONITORING LOOP ---
        try:
            while True:
                print(f"\n[{time.strftime('%H:%M:%S')}] Checking for projects...")
                
                # reload to get fresh data
                try:
                    # Using domcontentloaded is faster and less prone to timeout than networkidle
                    page.reload(timeout=60000) 
                    page.wait_for_load_state("domcontentloaded", timeout=60000)
                except Exception as e:
                    print(f"Error reloading page: {e}")
                    # If reload fails, just wait a bit and try loop again
                    time.sleep(10)
                    continue

                found_projects = []
                new_project_found = None
                
                found_projects = []
                new_project_found = None
                
                try:
                    active_tables = page.locator(".active-table")
                    count_tables = active_tables.count()
                    
                    target_table = None
                    
                    # Scan all tables for potential projects
                    for i in range(count_tables):
                        table = active_tables.nth(i)
                        
                        # Get all text from this table
                        table_text = table.inner_text()
                        
                        # Check signatures of the Project table
                        # The "In Progress" table has "Started" and "Expires".
                        # The "Projects" table has "Name", "Pay", "Tasks", "Created".
                        
                        is_in_progress_table = False
                        
                        # PRIORITY 1: Check for tables to IGNORE/SKIP
                        
                        if "Total Time Reported" in table_text or "Report Time" in table_text:
                            # This is the Report Time table. SKIP IT.
                            print(f"[DEBUG] Table {i} identified as 'Report Time'. Skipping.")
                            continue

                        if "Qualifications" in table_text and "No qualifications are currently available" in table_text:
                            # This is the qualifications table and it's empty
                            continue

                        # PRIORITY 2: Check for "In Progress" (Higher priority than standard projects)
                        if "Expires" in table_text:
                            # This is the "In Progress Tasks" table.
                            # We WANT to check this first (if user wants to resume work).
                            is_in_progress_table = True
                            print(f"[DEBUG] Table {i} identified as 'In Progress Tasks'. Scanning...")
                        
                        # PRIORITY 3: Standard Projects Table
                        elif "Pay" in table_text:
                             # This is the standard "Projects" table.
                             pass
                        
                        else:
                             # Some other table?
                             continue

                        # If we are here, it might be the projects table.
                        lines = [line.strip() for line in table_text.split('\n') if line.strip()]
                        
                        headers = ["Name", "Pay", "Tasks", "Created", "Hide", "Projects", "Project", "Qualifications", "In Progress Tasks", "Report Time", "Total Time Reported", "Search", "Ctrl+S", "Filter and sort options", "Started", "Expires"]
                        
                        for text in lines:
                            if text in headers or text in found_projects:
                                continue
                                
                            # Filter ignored projects
                            is_ignored = False
                            for ignored in config.IGNORED_PROJECTS:
                                if ignored in text:
                                    is_ignored = True
                                    break
                            
                            if is_ignored:
                                found_projects.append(f"{text} [IGNORED]")
                                continue
                            
                            # Additional filters for table noise
                            if text.startswith("$") or text.endswith("/hr") or text in ["0", "1", "2"]: # fast heuristic for Pay/Task count
                                continue
                            if len(text) < 4: # Too short
                                continue
                                
                            # Filter dates (e.g. "May 23", "Dec 1", "2024-01-01")
                            if re.match(r"^[A-Z][a-z]{2}\s\d{1,2}(?:,\s\d{4})?$", text):
                                continue # It's a date
                            
                            # Filter relatives times (e.g. "22 minutes ago", "1 hour ago", "in 2 hours")
                            if re.search(r"\d+\s+(minute|hour|day|second)s?\s+(ago|left)", text, re.IGNORECASE):
                                continue
                            if re.search(r"in\s+\d+\s+(minute|hour|day|second)s?", text, re.IGNORECASE):
                                continue

                            # If we are here, 'text' is a potential new project!
                            found_projects.append(text)
                            
                            # Find the clickable element for this text
                            candidate = table.get_by_text(text, exact=True).first
                            
                            if candidate.is_visible():
                                new_project_found = candidate
                                print(f"[INFO] New Project Detected: {text}")
                                break
                        
                        if new_project_found:
                            break

                except Exception as e:
                    print(f"Error scanning projects: {e}")
                    found_projects = []

                print(f"Projects visible: {found_projects}")
                
                if new_project_found:
                    # --- ACTION PHASE ---
                    project_name = new_project_found.inner_text().strip()
                    notifier.alert(project_name)
                    
                    print(f"Clicking project: {project_name}")
                    try:
                        # Click logic
                        # Handle potential new page or same page
                        try:
                            with browser.expect_page(timeout=3000) as new_page_info:
                                new_project_found.click()
                            project_page = new_page_info.value
                            print("Project opened in new tab.")
                        except Exception:
                            # Timeout or other error -> Assumption: Opened in same tab
                            try:
                                # wait for navigation or load state on current page
                                page.wait_for_load_state("domcontentloaded", timeout=5000)
                            except:
                                pass
                            project_page = page
                            print("Project opened in same tab (or Click did not trigger navigation).")
                        
                        project_page.wait_for_load_state("domcontentloaded")
                        print("Inside Project. waiting for user activity or timeout...")
                        
                        # Wait for up to 5 minutes for USER ACTIVITY
                        user_active = notifier.wait_for_user_activity(config.PROJECT_WAIT_TIME)
                        
                        if user_active:
                            print("[LOG] User activity detected! Pausing automation.")
                            print("Automation is paused while you work. Will resume when you navigate back to the projects list.")
                            
                            # Wait until we are back on the Worker URL
                            # We poll the URL every few seconds
                            while True:
                                try:
                                    current_url = page.url
                                    
                                    if "workers/projects" in current_url:
                                        # Check if it looks like a specific project ID
                                        parts = current_url.split("workers/projects")
                                        if len(parts) > 1:
                                            suffix = parts[1]
                                            # suffix might be "" or "/" or "?..." or "/123..."
                                            # We want to match ONLY if it's the list, NOT a project detail page.
                                            # Project detail pages usually have IDs like /workers/projects/Z2...
                                            
                                            if suffix == "" or suffix == "/" or suffix.startswith("?") or (suffix.startswith("/") and len(suffix) < 5 and "?" in suffix):
                                                print(f"Detected return to Projects list ({current_url}). Resuming monitoring.")
                                                break
                                    
                                    # Fallback: exact match check
                                    if config.WORKER_URL in page.url and "projects/" not in page.url: # flawed heuristic but kept as backup
                                         pass 

                                    time.sleep(3)
                                except Exception as e:
                                    print(f"Error in pause loop: {e}")
                                    break
                            
                            # Continue main monitoring loop
                            continue

                        else:
                            print("Time is up and no activity detected. Exiting project...")
                        
                        # Scroll to bottom
                        project_page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        time.sleep(1)
                        
                        # Click "Exit Work Mode"
                        # Search for button with text "Exit Work Mode" or similar.
                        # It might be "Skip", "Exit", etc. User said "Exit Work Mode".
                        exit_btn = project_page.get_by_text("Exit Work Mode", exact=False)
                        
                        if exit_btn.count() > 0:
                            print("Clicking Exit Work Mode...")
                            exit_btn.click()
                            
                            # Handle confirmation dialog if it appears
                            time.sleep(2)
                            
                            # Validating the modal exists
                            # The modal usually has text "Are you sure you want to exit?"
                            # We search for a button with text "Exit Work Mode" inside a dialog or specifically the second distinct one.
                            
                            # Try 1: Button inside a dialog role
                            confirm_btn = project_page.locator("div[role='dialog'] button").filter(has_text="Exit Work Mode")
                            
                            # Try 2: If finding by role fails, try scoping by modal text content
                            if confirm_btn.count() == 0:
                                confirm_btn = project_page.locator("div").filter(has_text="Are you sure you want to exit?").locator("button").filter(has_text="Exit Work Mode")
                            
                            # Try 3: Fallback to just "last" button with that text (modal is usually last in DOM)
                            if confirm_btn.count() == 0:
                                confirm_btn = project_page.locator("button").filter(has_text="Exit Work Mode").last

                            if confirm_btn.count() > 0 and confirm_btn.is_visible():
                                print("Confirming exit...")
                                confirm_btn.click()
                            else:
                                print("No confirmation dialog detected or button not found.")
                            
                            print("Exited Work Mode due to inactivity. Stopping automation as requested.")
                            break # Break the main monitoring loop

                        else:
                            print("Exit button not found. Trying to go back directly.")
                            # Fallback: Navigate back to worker url
                            if project_page != page:
                                project_page.close()
                            else:
                                page.goto(config.WORKER_URL)

                        print("Returning to monitoring...")
                        
                        
                        # Make sure we are back on the main list
                        if project_page == page:
                            page.wait_for_url(f"**{config.WORKER_URL}**")

                    except Exception as e:
                        print(f"Error dealing with project: {e}")
                        # Ensure we get back to main page if stuck
                        try:
                            page.goto(config.WORKER_URL)
                        except:
                            pass

                else:
                    print(f"No new projects. Waiting {config.REFRESH_INTERVAL}s...")
                    # Wait for next interval
                    # We sleep in checking loop? Or wait function?
                    # Sleep is fine.
                    time.sleep(config.REFRESH_INTERVAL)
        
        except KeyboardInterrupt:
            print("Stopping automation...")
        finally:
            browser.close()

if __name__ == "__main__":
    main()
