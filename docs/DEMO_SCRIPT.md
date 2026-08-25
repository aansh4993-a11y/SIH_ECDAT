# ECDAT Live Pitch & Demo Script (3-Minute Walkthrough)

This script guides you through a high-impact, 3-minute pitch of the **Enterprise Cryptographic Discovery & Analysis Tool (ECDAT)**, utilizing the hosted production layout.

---

## Pitch Timeline Overview
* **0:00 - 0:45**: Hero Page & Target Submission
* **0:45 - 1:30**: Scan Status Polling & Executive Summary Dashboard
* **1:30 - 2:15**: Classically Broken Ciphers & Mosca Math Investigations
* **2:15 - 3:00**: Live Metadata Overrides, CBOM Download & Closing

---

## Step-by-Step Walkthrough

### Phase 1: Problem Statement & Submission (0:00 - 0:45)
1. **Prepare**: Open your browser to the clean, dark-themed home page (hosted on Vercel).
2. **Talk**:
   > "Most enterprises have no idea what cryptographic algorithms are buried inside their source code. When quantum computers arrive, current public-key encryption will collapse. ECDAT solves this by automating cryptographic discovery, evaluating exposure timelines dynamically, and prescribing NIST-standardized Post-Quantum Cryptography (PQC) migration paths."
3. **Action**: 
   * Click **Start New Scan** to transition to `/scans/new`.
   * In Option 1 (Git Repository URL), paste a test repository (e.g., `https://github.com/Hacking-Guru-098/test-repo-ecdat-v2`).
   * Set **Risk Horizon Z** (Years to Q-Day) to `12.0` years.
   * Click **Start Security Scan**.
4. **Talk**:
   > "We submit our codebase for analysis. The backend FastAPI service (hosted on Render) pulls the code and triggers our AST parser to analyze imports and function calls in real-time, completely bypassing comments or string literals to ensure zero false positives."

---

### Phase 2: Scanning & Executive Summary (0:45 - 1:30)
1. **Prepare**: The page redirects to `/scans/[id]` showing a loading spinner while polling.
2. **Talk**:
   > "In under 5 seconds, the codebase is processed. A non-technical manager immediately gets a high-level view of our cryptographic risk posture. We see the total findings count and a color-coded risk tier breakdown: Critical, Elevated, and Monitored."
3. **Action**:
   * Scroll down to the findings table.
   * Filter by **Critical** risk tier using the table controls.
4. **Talk**:
   > "We can filter findings instantly. We identify weak legacy algorithms—like MD5 and RC4—as well as Shor's-vulnerable asymmetric keys."

---

### Phase 3: Classically Broken vs. Mosca Math (1:30 - 2:15)
1. **Action**:
   * Click on the detail link for a classically broken finding (e.g. **RC4** or **MD5**).
2. **Talk**:
   > "Let's inspect RC4. ECDAT short-circuits this immediately to **Critical**. Because RC4 is classically broken today, it poses an immediate security liability. The Mosca timeline math card below displays exposure statistics for reference, but explicitly highlights that classical breaks override the timeline."
3. **Action**:
   * Click **← Back to Scan Dashboard**.
   * Click on a key size finding (e.g. **1024-bit RSA** key).
4. **Talk**:
   > "Next, look at the 1024-bit RSA key. For quantum-vulnerable algorithms, the Mosca risk engine compares data lifetime *X* and migration time *Y* against risk horizon *Z*. Here, *X + Y* exceeds *Z*, flagging it as Critical, and ECDAT prescribes Kyber or Dilithium as PQC replacements."

---

### Phase 4: Overrides & CBOM Export (2:15 - 3:00)
1. **Talk**:
   > "What if we reduce this key's exposure? We can simulate mitigation live."
2. **Action**:
   * In the **Manual Override** sidebar, change **Data Lifetime (X)** from `10.0` to `1.0` year.
   * Click **Apply Overrides**.
3. **Talk**:
   > "By shortening the data lifetime, our total exposure timeline falls safely below the Q-day horizon. The risk tier and recommendation instantly re-evaluate to **Monitored**."
4. **Action**:
   * Click **← Back to Scan Dashboard**.
   * Click **Export CBOM**.
5. **Talk**:
   > "With our risks managed, we export our standardized Cryptographic Bill of Materials (CBOM) JSON, ready to plug directly into enterprise compliance pipelines. ECDAT takes cryptographic debt from invisible to actionable in seconds. Thank you."
