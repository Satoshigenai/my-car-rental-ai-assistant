import streamlit as st
import os
import random
from dotenv import load_dotenv
from openai import OpenAI

def get_sample_rental_options(car_type):
    return [
        {
            "Provider": "Enterprise",
            "Car Type": car_type,
            "Estimated Price": 420,
            "Mileage": "Unlimited",
            "Cancellation": "Free",
            "Rating": 4.6,
            "Notes": "Best overall service and flexibility"
        },
        {
            "Provider": "Hertz",
            "Car Type": car_type,
            "Estimated Price": 390,
            "Mileage": "Unlimited",
            "Cancellation": "Paid",
            "Rating": 4.3,
            "Notes": "Good price, but cancellation may cost extra"
        },
        {
            "Provider": "Budget",
            "Car Type": car_type,
            "Estimated Price": 350,
            "Mileage": "Limited",
            "Cancellation": "Free",
            "Rating": 4.0,
            "Notes": "Cheapest option, but mileage restriction applies"
        },
        {
            "Provider": "Avis",
            "Car Type": car_type,
            "Estimated Price": 455,
            "Mileage": "Unlimited",
            "Cancellation": "Free",
            "Rating": 4.4,
            "Notes": "Reliable option with flexible cancellation"
        }
    ]

def create_booking_reference():
    return "CR-" + str(random.randint(100000, 999999))

def extract_budget_amount(budget_text):
    digits = ""

    for char in budget_text:
        if char.isdigit():
            digits += char

    if digits == "":
        return None

    return int(digits)

def recommend_best_option(options, preference, budget_text):
    budget_amount = extract_budget_amount(budget_text)

    # Filter options within budget
    if budget_amount is not None:
        affordable_options = [
            option for option in options
            if option["Estimated Price"] <= budget_amount
        ]
    else:
        affordable_options = options

    # If no option is within budget
    if len(affordable_options) == 0:
        cheapest_option = min(options, key=lambda x: x["Estimated Price"])

        return None, options, {
            "budget_amount": budget_amount,
            "cheapest_option": cheapest_option,
            "message": (
                f"No rental option is available within your budget of CAD {budget_amount}. "
                f"The cheapest available option is {cheapest_option['Provider']} at "
                f"CAD {cheapest_option['Estimated Price']}."
            )
        }

    best_option = None
    best_score = -1

    for option in affordable_options:
        score = 0

        if option["Estimated Price"] <= 350:
            score += 3
        elif option["Estimated Price"] <= 400:
            score += 2
        else:
            score += 1

        if option["Mileage"] == "Unlimited":
            score += 2

        if option["Cancellation"] == "Free":
            score += 2

        if option["Rating"] >= 4.5:
            score += 3
        elif option["Rating"] >= 4.2:
            score += 2
        else:
            score += 1

        if preference == "Cheapest total price" and option["Estimated Price"] == min(o["Estimated Price"] for o in affordable_options):
            score += 3

        if preference == "Best rated provider" and option["Rating"] == max(o["Rating"] for o in affordable_options):
            score += 3

        if preference == "Unlimited mileage" and option["Mileage"] == "Unlimited":
            score += 3

        if preference == "Free cancellation" and option["Cancellation"] == "Free":
            score += 3

        option["Score"] = score

        if score > best_score:
            best_score = score
            best_option = option

    return best_option, options, None

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.set_page_config(page_title="My Car Rental AI Assistant", layout="wide")

st.title("🚗 My Car Rental AI Assistant")
st.write("Find and compare car rental options safely before booking.")

st.subheader("Enter Your Trip Details")

pickup_location = st.text_input("Pickup Location", placeholder="Example: Toronto Pearson Airport")
pickup_date = st.date_input("Pickup Date")
pickup_time = st.time_input("Pickup Time")

return_location = st.text_input("Return Location", placeholder="Example: Toronto Pearson Airport")
return_date = st.date_input("Return Date")
return_time = st.time_input("Return Time")

car_type = st.selectbox(
    "Preferred Car Type",
    ["Economy", "Compact", "Midsize", "SUV", "Luxury", "Minivan"]
)

budget = st.text_input("Budget", placeholder="Example: CAD 400 total")
driver_age = st.number_input("Driver Age", min_value=18, max_value=100, value=30)

preference = st.selectbox(
    "Main Preference",
    [
        "Cheapest total price",
        "Best rated provider",
        "Unlimited mileage",
        "Full insurance included",
        "Free cancellation",
        "Best overall value"
    ]
)

search_mode = st.radio(
    "Search Mode",
    [
        "Demo Mode - Sample Data",
        "Real Mode - API Search"
    ]
)

notes = st.text_area(
    "Additional Notes",
    placeholder="Example: Need automatic transmission, no hidden fees, airport pickup preferred"
)

if st.button("Generate Rental Search Plan"):
    prompt = f"""
    You are a car rental assistant.

    Based on the trip details below, create a clear car rental search plan.
    Do not invent real prices.
    Do not make a booking.
    Do not ask for payment details.

    Trip Details:
    Pickup Location: {pickup_location}
    Pickup Date: {pickup_date}
    Pickup Time: {pickup_time}
    Return Location: {return_location}
    Return Date: {return_date}
    Return Time: {return_time}
    Car Type: {car_type}
    Budget: {budget}
    Driver Age: {driver_age}
    Preference: {preference}
    Additional Notes: {notes}

    Provide:
    1. Search strategy
    2. Websites/providers to check
    3. Comparison criteria
    4. Red flags to watch
    5. Recommended next step
    """

    with st.spinner("Preparing your rental search plan..."):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You help users compare car rentals safely and clearly."},
                {"role": "user", "content": prompt}
            ]
        )

        st.subheader("✅ Rental Search Plan")
        st.write(response.choices[0].message.content)
        if search_mode == "Demo Mode - Sample Data":
            rental_options = get_sample_rental_options(car_type)
        else:
            st.warning(
                "🚧 Real API search mode is under development. "
                "Provider API integration will be added soon."
            )
            rental_options = []

        if len(rental_options) == 0:
            st.info(
                "🚧 Real provider integration coming soon.\n\n"
                "Future versions will connect to live rental providers."
            )
            st.stop()

        best_option, scored_options, budget_warning = recommend_best_option(
            rental_options,
            preference,
            budget
        )

        st.subheader("📊 Rental Options Comparison")
        st.table(scored_options)

        st.subheader("🏆 Recommended Option")

        if budget_warning:
            st.warning(budget_warning["message"])

        else:
            st.success(
                f"{best_option['Provider']} - {best_option['Car Type']} "
                f"at estimated CAD {best_option['Estimated Price']}"
            )

            st.write("### Why this option?")
            st.write(
                f"This option scored highest based on your preference: **{preference}**. "
                f"It offers {best_option['Mileage'].lower()} mileage, "
                f"{best_option['Cancellation'].lower()} cancellation, "
                f"and has a rating of {best_option['Rating']}."
            )

            st.subheader("📝 Prepare Booking Request")

            booking_summary = {
                "Provider": best_option["Provider"],
                "Car Type": best_option["Car Type"],
                "Pickup Location": pickup_location,
                "Pickup Date": str(pickup_date),
                "Pickup Time": str(pickup_time),
                "Return Location": return_location,
                "Return Date": str(return_date),
                "Return Time": str(return_time),
                "Estimated Price": f"CAD {best_option['Estimated Price']}",
                "Payment Status": "Not Paid"
            }

            st.table([booking_summary])

            approval = st.checkbox(
                "I approve preparing this booking request without payment"
            )

            if approval:
                if st.button("Submit Booking Request"):

                    booking_ref = create_booking_reference()

                    st.success("✅ Booking request prepared successfully")
                    st.write("Booking Reference:", booking_ref)
                    st.write("Status: Pending provider confirmation")

                    st.warning(
                        "No payment has been made. User must complete payment directly with provider."
                    )