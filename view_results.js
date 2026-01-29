document.addEventListener('DOMContentLoaded', function() {
    const resultsTable = document.getElementById('results-table'); // Get the table element

    fetch('/get_results')
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => {throw new Error(err.error)}); // Throw error with message from server
            }
            return response.json();
        })
        .then(data => {
            if (data && data.results && Array.isArray(data.results)) {
                // Clear the table first (important if you're fetching multiple times)
                resultsTable.innerHTML = '';  // Or resultsTable.innerHTML = "<tr><th>Candidate</th><th>Votes</th></tr>"; if you want to keep the header

                const headerRow = resultsTable.insertRow();
                const headerCell1 = headerRow.insertCell();
                const headerCell2 = headerRow.insertCell();
                headerCell1.textContent = "Candidate";
                headerCell2.textContent = "Votes";


                data.results.forEach(result => {
                    const row = resultsTable.insertRow();
                    const cell1 = row.insertCell();
                    const cell2 = row.insertCell();

                    cell1.textContent = result.name;
                    cell2.textContent = result.votes;
                });
            } else {
                console.error("Invalid data received from /get_results:", data);
                // Display an error message to the user
                resultsTable.innerHTML = '<tr><td colspan="2">Error loading results.</td></tr>';
            }
        })
        .catch(error => {
            console.error('Error fetching results:', error);
            // Display the error message to the user
            resultsTable.innerHTML = `<tr><td colspan="2">${error.message}</td></tr>`;
        });
});