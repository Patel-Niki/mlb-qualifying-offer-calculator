from flask import Flask, render_template, request, jsonify
import requests
from bs4 import BeautifulSoup
import re

app = Flask(__name__)

DATA_URL = "https://questionnaire-148920.appspot.com/swe/data.html"


def fetch_salaries():
    """
    Returns:
        valid_salaries (list[float])
        invalid_count (int)
        error_message (str | None)
    """

    try:
        response = requests.get(DATA_URL, timeout=10)
        response.raise_for_status()
    except Exception as e:
        return [], 0, f"Error fetching data: {e}"

    soup = BeautifulSoup(response.text, "html.parser")

    rows = soup.find_all("tr")

    valid_salaries = []
    invalid_count = 0

    for row in rows[1:]:  # skip header
        cols = row.find_all("td")
        if len(cols) < 2:
            continue

        salary_text = cols[1].get_text(strip=True)

       # Extract "$1,234,567" format
        match = re.search(r"\$([\d,]+)", salary_text)

        if not match:
            invalid_count += 1
            continue

        try:
            value = float(match.group(1).replace(",", ""))
            if value > 0:
                valid_salaries.append(value)
            else:
                invalid_count += 1
        except:
            invalid_count += 1

    valid_salaries.sort(reverse=True)

    return valid_salaries, invalid_count


@app.route("/")
def index():
    salaries, invalid = fetch_salaries()

    n = int(request.args.get("n", 125))

    if len(salaries) < n:
        return "Not enough salary data found."

    top = salaries[:n]
    qualifying_offer = sum(top) / n

    return render_template(
        "index.html",
        qualifying_offer=format_money(qualifying_offer),
        total_valid=len(salaries),
        total_invalid=invalid,
        salaries=salaries,
        n=n
    )


@app.route("/api/data")
def api_data():
    salaries, invalid = fetch_salaries()

    top = salaries[:125]
    q = sum(top) / 125

    return jsonify({
        "qualifying_offer": q,
        "valid": len(salaries),
        "invalid": invalid,
    })

def format_money(num):
    return "${:,.2f}".format(num)


if __name__ == "__main__":
    app.run()
