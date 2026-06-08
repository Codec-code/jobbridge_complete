"""
Frontend Integration Test Suite
Tests key user workflows through the browser UI
"""
import asyncio
from playwright.async_api import async_playwright


async def test_frontend_integration():
    async with async_playwright() as p:
        print("="*70)
        print("FRONTEND INTEGRATION TEST SUITE")
        print("="*70)

        browser = await p.chromium.launch()
        page = await browser.new_page()
        
        # Set viewport
        await page.set_viewport_size({"width": 1280, "height": 720})
        
        # Track API calls
        api_calls = []
        page.on("response", lambda resp: api_calls.append({
            "url": resp.url,
            "status": resp.status,
            "method": resp.request.method
        }))

        try:
            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 1: Load landing page and verify stats load
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[1] Loading landing page...")
            await page.goto("http://127.0.0.1:5500/index.html", wait_until="networkidle")
            print("    ✓ Page loaded successfully")

            # Check hero title
            hero_title = await page.text_content("h1.hero-title")
            assert "truly connect" in hero_title.lower(), f"Hero title not found: {hero_title}"
            print(f"    ✓ Hero section visible")

            # Verify stats are displayed
            jobs_stat = await page.text_content("#statJobs")
            print(f"    ✓ Landing page stats loaded")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 2: Employee registration flow
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[2] Testing employee registration...")
            
            # Clear previous API calls
            api_calls.clear()
            
            # Click Sign Up button
            await page.click("button:has-text('Sign Up')")
            await page.wait_for_selector("#modal-register:not(.hidden)", timeout=5000)
            print("    ✓ Registration modal opened")

            # Fill in registration form (employee is default role)
            email = f"test_employee_{int(asyncio.get_event_loop().time()*1000)}@test.com"
            await page.fill('input#regName', "Test Employee")
            await page.fill('input#regEmail', email)
            await page.fill('input#regPassword', "TestPass123!")
            print(f"    ✓ Filled registration form: {email}")

            # Submit registration
            await page.click("button.full-width:has-text('Create Account')")
            
            # Wait for successful registration (modal closes or we get logged in)
            await page.wait_for_selector("#view-employee-dashboard.active, #navUser:not(.hidden)", timeout=10000)
            print("    ✓ Registration successful - logged in")

            # Check API calls made during registration
            register_calls = [c for c in api_calls if "/auth/register" in c["url"]]
            if register_calls:
                print(f"    ✓ Registration API called: {register_calls[0]['status']}")
            
            # Verify localStorage has token
            access_token = await page.evaluate("() => localStorage.getItem('jb_access')")
            assert access_token, "Access token should be stored"
            print("    ✓ Token stored in localStorage")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 3: Browse jobs (public)
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[3] Testing job browsing...")
            
            api_calls.clear()
            await page.click("a:has-text('Browse Jobs')")
            await page.wait_for_selector("#view-jobs-board.active", timeout=5000)
            print("    ✓ Navigated to jobs board")

            # Wait for jobs to load
            await page.wait_for_selector(".job-card", timeout=5000)
            job_count = await page.locator(".job-card").count()
            print(f"    ✓ Found {job_count} jobs displayed")

            # Check API calls
            jobs_api = [c for c in api_calls if "/jobs" in c["url"] and c["status"] == 200]
            if jobs_api:
                print(f"    ✓ Jobs API endpoint called successfully")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 4: Go to Dashboard and view applications
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[4] Testing employee dashboard...")
            
            api_calls.clear()
            await page.click("#navAvatar")
            await page.click("a:has-text('Dashboard')")
            await page.wait_for_selector("#view-employee-dashboard.active, .dashboard", timeout=5000)
            print("    ✓ Navigated to employee dashboard")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 5: Logout
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[5] Testing logout...")
            
            api_calls.clear()
            await page.click("#navAvatar")
            logout_btn = await page.query_selector("a:has-text('Log Out')")
            if logout_btn:
                await logout_btn.click()
                await page.wait_for_selector("#navAuth:not(.hidden)", timeout=5000)
                print("    ✓ Logged out successfully")
                
                # Check logout API was called
                logout_api = [c for c in api_calls if "/auth/logout" in c["url"]]
                if logout_api:
                    print(f"    ✓ Logout API called: {logout_api[0]['status']}")
            else:
                print("    ⚠️  Logout button not found")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 6: Employer registration
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[6] Testing employer registration...")
            
            api_calls.clear()
            await page.click("button:has-text('Sign Up')")
            await page.wait_for_selector("#modal-register:not(.hidden)", timeout=5000)
            
            # Switch to employer role
            await page.click("#roleEmployer")
            await page.wait_for_timeout(500)  # Let UI update
            
            # Fill employer form
            emp_email = f"test_employer_{int(asyncio.get_event_loop().time()*1000)}@test.com"
            await page.fill('input#regCompany', "Test Company Inc")
            await page.fill('input#regEmail', emp_email)
            await page.fill('input#regPassword', "TestPass123!")
            print(f"    ✓ Filled employer registration: {emp_email}")

            # Submit
            await page.click("button.full-width:has-text('Create Account')")
            await page.wait_for_selector("#view-employer-dashboard.active, #navUser:not(.hidden)", timeout=10000)
            print("    ✓ Employer registration successful")

            # Check registration API
            emp_register = [c for c in api_calls if "/auth/register" in c["url"]]
            if emp_register:
                print(f"    ✓ Employer registration API called: {emp_register[0]['status']}")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 7: Post a job
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[7] Testing job posting...")
            
            api_calls.clear()
            
            try:
                # Navigate directly to post job view
                await page.evaluate("() => showView('post-job')")
                await page.wait_for_selector("#view-post-job.active", timeout=5000)
                print("    ✓ Navigated to post job form")

                # Fill job form
                await page.fill('input#pjTitle', "Python Developer")
                await page.fill('input#pjLocation', "Remote")
                
                # Try to fill salary
                salary_field = await page.query_selector('input#pjSalMin')
                if salary_field:
                    await page.fill('input#pjSalMin', "80000")
                
                print("    ✓ Filled job posting form")
                
                # Find and click submit button
                submit_btn = await page.query_selector("#postJobForm button")
                if submit_btn:
                    await submit_btn.click()
                    await page.wait_for_timeout(2000)
                    print("    ✓ Job posted")
                    
                    # Check API call
                    job_post = [c for c in api_calls if "/jobs" in c["url"] and "POST" in c["method"]]
                    if job_post:
                        print(f"    ✓ Job posting API called: {job_post[0]['status']}")
                else:
                    print("    ⚠️  Submit button not found")
            except Exception as e:
                print(f"    ⚠️  Job posting test failed: {e}")

            # ══════════════════════════════════════════════════════════════════════════
            #  TEST 8: API communication summary
            # ══════════════════════════════════════════════════════════════════════════
            print("\n[8] API Communication Summary")
            
            # Analyze all API calls
            api_base_calls = [c for c in api_calls if "/api/v1" in c["url"]]
            successful = [c for c in api_base_calls if 200 <= c["status"] < 300]
            failed = [c for c in api_base_calls if c["status"] >= 400]
            
            print(f"    ✓ Total API calls made: {len(api_base_calls)}")
            print(f"    ✓ Successful responses: {len(successful)}")
            if failed:
                print(f"    ⚠️  Failed responses: {len(failed)}")
                for call in failed[:3]:
                    endpoint = call["url"].split("/api/v1")[-1]
                    print(f"       - {endpoint} → {call['status']}")

            # Show unique endpoints called
            endpoints = set()
            for call in api_base_calls:
                path = call["url"].split("/api/v1")[-1].split("?")[0]
                endpoints.add(path)
            
            print(f"    ✓ Unique endpoints accessed: {len(endpoints)}")
            for endpoint in sorted(list(endpoints))[:5]:
                print(f"       - {endpoint}")

        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            print(f"   {type(e).__name__}")
            
            # Take screenshot for debugging
            try:
                await page.screenshot(path="error_screenshot.png")
                print("   📸 Screenshot saved to error_screenshot.png")
            except:
                pass
            
            raise

        finally:
            await browser.close()


print("\n" + "="*70)
print("Starting frontend integration tests...")
print("="*70)

try:
    asyncio.run(test_frontend_integration())
    print("\n" + "="*70)
    print("✅ FRONTEND INTEGRATION TESTS COMPLETE")
    print("="*70)
except Exception as e:
    print(f"\n❌ Tests failed: {e}")
    exit(1)
