
document.addEventListener("DOMContentLoaded", function () {

    const tripForm = document.getElementById("tripForm");
    const generateButton = document.getElementById("generateButton");
    const loading = document.getElementById("loading");
    const tripResult = document.getElementById("tripResult");

    if (!tripForm) {
        return;
    }

    tripForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const destination =
            document.getElementById("destination").value.trim();

        const budget =
            Number(document.getElementById("budget").value);

        const duration =
            Number(document.getElementById("duration").value);

        const travelStyle =
            document.getElementById("travelStyle").value;

        const interests = Array.from(
            document.querySelectorAll(
                ".interest-option input:checked"
            )
        ).map(input => input.value);

        if (!destination || destination.length > 100) {
            showMessage("Please enter a valid destination.", "error");
            return;
        }

        if (!Number.isFinite(budget) || budget <= 0) {
            showMessage("Please enter a valid budget.", "error");
            return;
        }

        if (!Number.isInteger(duration) ||
            duration < 1 || duration > 30) {

            showMessage(
                "Trip duration must be between 1 and 30 days.",
                "error"
            );

            return;
        }

        generateButton.disabled = true;
        generateButton.textContent = "Generating Your Trip...";

        loading.style.display = "block";
        tripResult.innerHTML = "";

        try {

            const response = await fetch("/generate-trip", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    destination: destination,
                    budget: budget,
                    duration: duration,
                    interests: interests,
                    travel_style: travelStyle
                })

            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Unable to generate your trip."
                );
            }

            displayItinerary(data.itinerary);

        } catch (error) {

            showMessage(
                error.message || "Something went wrong. Please try again.",
                "error"
            );

        } finally {

            loading.style.display = "none";

            generateButton.disabled = false;

            generateButton.textContent =
                "Generate My Travel Plan ✨";

        }

    });


    function showMessage(message, type) {

        tripResult.innerHTML = "";

        const messageBox = document.createElement("div");

        messageBox.className = "result-message " + type;

        messageBox.textContent = message;

        tripResult.appendChild(messageBox);

    }


    function displayItinerary(itinerary) {

        tripResult.innerHTML = "";

        const container = document.createElement("div");

        container.className = "itinerary-container";

        const title = document.createElement("h2");

        title.textContent =
            itinerary.trip_title || "Your Travel Itinerary";

        container.appendChild(title);

        const overview = document.createElement("p");

        overview.className = "itinerary-overview";

        overview.textContent =
            itinerary.overview || "Your personalized travel plan.";

        container.appendChild(overview);


        const destination = document.createElement("p");

        destination.className = "itinerary-destination";

        destination.textContent =
            "📍 Destination: " + (itinerary.destination || "");

        container.appendChild(destination);


        const totalCost = document.createElement("div");

        totalCost.className = "total-cost";

        totalCost.textContent =
            "Estimated Total Cost: " +
            (itinerary.currency || "INR") + " " +
            formatNumber(itinerary.estimated_total_cost);

        container.appendChild(totalCost);


        const daysHeading = document.createElement("h3");

        daysHeading.textContent = "Your Day-wise Travel Plan";

        container.appendChild(daysHeading);


        if (Array.isArray(itinerary.days)) {

            itinerary.days.forEach(function (day, index) {

                const dayCard = document.createElement("div");

                dayCard.className = "day-card";

                const dayTitle = document.createElement("h3");

                dayTitle.textContent =
                    "Day " + (day.day || index + 1) +
                    ": " + (day.title || "Explore");

                dayCard.appendChild(dayTitle);


                addDetail(dayCard, "🌅 Morning", day.morning);

                addDetail(dayCard, "☀️ Afternoon", day.afternoon);

                addDetail(dayCard, "🌆 Evening", day.evening);

                addDetail(dayCard, "🍽 Food Suggestions", day.food);


                const cost = document.createElement("p");

                cost.className = "day-cost";

                cost.textContent =
                    "Estimated Daily Cost: " +
                    (itinerary.currency || "INR") + " " +
                    formatNumber(day.estimated_cost);

                dayCard.appendChild(cost);

                container.appendChild(dayCard);

            });

        }


        if (Array.isArray(itinerary.travel_tips)) {

            const tipsHeading = document.createElement("h3");

            tipsHeading.textContent = "Travel Tips";

            container.appendChild(tipsHeading);

            const tipsList = document.createElement("ul");

            tipsList.className = "travel-tips";

            itinerary.travel_tips.forEach(function (tip) {

                const item = document.createElement("li");

                item.textContent = tip;

                tipsList.appendChild(item);

            });

            container.appendChild(tipsList);

        }


        const note = document.createElement("p");

        note.className = "verification-note";

        note.textContent =
            "Note: Estimated costs and AI suggestions are approximate. " +
            "Verify local prices, opening hours, transport and travel " +
            "requirements before making arrangements.";

        container.appendChild(note);

        tripResult.appendChild(container);

        container.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    }


    function addDetail(parent, heading, value) {

        if (!value) {
            return;
        }

        const detail = document.createElement("p");

        detail.className = "day-detail";

        const label = document.createElement("strong");

        label.textContent = heading + ": ";

        detail.appendChild(label);

        detail.appendChild(
            document.createTextNode(String(value))
        );

        parent.appendChild(detail);

    }


    function formatNumber(value) {

        const number = Number(value);

        if (!Number.isFinite(number)) {
            return "Not available";
        }

        return number.toLocaleString("en-IN", {
            maximumFractionDigits: 2
        });

    }

});
