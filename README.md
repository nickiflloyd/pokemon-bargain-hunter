# 🎴 Nicki's Pokémon Bargain Hunter — Version 1

A colourful, phone-friendly **manual bargain checker** for Pokémon cards spotted on Vinted. No programming or work-laptop installation needed once hosted.

## What it does
- Calculates **total cost = listing price + postage + buyer fees**.
- Calculates **potential saving = estimated market value − total cost** and discount as a percentage of market value.
- Rates potential bargains: 50%+ exceptional; 35–49% great; 20–34% worth considering; 10–19% small saving; below 10% not a strong bargain.
- Saves finds in a **temporary watchlist** that you can download as a CSV file.
- Opens an entered Vinted listing link.

**What it does NOT do yet:** search Vinted, identify cards from photos, retrieve live prices, automatically send alerts, or store your watchlist permanently. Market values must be checked and entered by you. Estimates are not guarantees.

## Publish from your personal device (no installation)

1. Download the ZIP file and **extract** it. You should see `app.py`, `requirements.txt`, and `README.md`.
2. Create a personal account at https://github.com/ (do not use your work credentials).
3. In GitHub, create a **new repository**, e.g. `pokemon-bargain-hunter`. For the simplest free Streamlit deployment, choose **Public**. **Do not upload passwords, personal details, API keys or private watchlists.**
4. In the new repository, choose **Add file → Upload files**. Upload **`app.py` and `requirements.txt`** from the extracted folder (you may also upload this README). Commit the files.
5. Open https://share.streamlit.io/ and sign in with GitHub.
6. Choose **Create app** / **Deploy app** and select your repository, branch `main`, and main file path **`app.py`**. Deploy.
7. When deployment completes, open the app's URL in **Safari on your iPhone**. Use Safari's Share menu → **Add to Home Screen** for an app-like shortcut.

> **Privacy:** A public GitHub repository exposes the code, not your in-app entries. Streamlit Community Cloud free hosting is not a private, password-protected personal service by default. Do not enter sensitive information. The temporary watchlist may disappear when the session ends or the app restarts. Download your CSV before leaving.

## How to use
1. Find a card on Vinted and note the exact card/set/number and condition.
2. Check a comparable market value manually using recent **sold** prices or suitable card market references, adjusting for language, variant and condition.
3. Enter the Vinted price, postage, buyer fees and your market estimate.
4. Tap **Check bargain**. Save promising results and download your watchlist.

## Later upgrades
- Card lookup by set/number and reference images.
- Durable private watchlist with authentication.
- Authorised price data integration.
- Automatic listing discovery and iPhone alerts **only if an allowed, reliable listing source is available**.

This project is unofficial and not affiliated with Pokémon or Vinted.
