document.addEventListener('DOMContentLoaded', function() {
    const candidateDropdown = document.getElementById('candidate');
    const castVoteForm = document.getElementById('castVoteForm');
    const voteMessage = document.getElementById('vote-message');
    const errorMessage = document.getElementById('error-message');

    fetch('/get_candidates')
    .then(response => response.json())
    .then(data => {
        candidateDropdown.innerHTML = ''; 

        if (data.error) {
            console.error("Error fetching candidates:", data.error);
            candidateDropdown.innerHTML = "<option disabled>Error loading candidates</option>";
            return;
        }

        if (!data.candidates || data.candidates.length === 0) {
            candidateDropdown.innerHTML = `<option disabled>No candidates available in ${data.location}</option>`;
            return;
        }

        let defaultOption = document.createElement("option");
        defaultOption.disabled = true;
        defaultOption.selected = true;
        defaultOption.textContent = `Select a candidate from ${data.location}`;
        candidateDropdown.appendChild(defaultOption);

        data.candidates.forEach(candidate => {
            let option = document.createElement("option");
            option.value = candidate;
            option.textContent = candidate;
            candidateDropdown.appendChild(option);
        });
    })
    .catch(error => {
        console.error("Error fetching candidates:", error);
        candidateDropdown.innerHTML = "<option disabled>Error loading candidates</option>";
    });

    castVoteForm.addEventListener('submit', function(event) {
        event.preventDefault();
        const candidate = document.getElementById('candidate').value;
    
        fetch('/cast_vote', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ candidate: candidate })
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(errorData => {
                    throw new Error(errorData.message || "Voting failed");
                });
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                const voteDetailsHTML = `
                    <div class="vote-details">
                        <h3>Vote Cast Successfully!</h3>
                        <p><strong>Unique Vote Hash:</strong> 
                            <span style="word-break: break-all;">${data.hash_value}</span>
                        </p>
                        <p><strong>Token Number:</strong> 
                            <span style="word-break: break-all;">${data.token_number}</span>
                        </p>
                        <div class="verification-note">
                            <strong>Important:</strong> Please save these details for vote verification. 
                            Take a screenshot or copy these numbers.
                        </div>
                    </div>
                `;
        
                voteMessage.innerHTML = voteDetailsHTML;
                voteMessage.style.display = 'block';
                errorMessage.style.display = 'none';
        
                setTimeout(() => {
                    window.location.href = '/voter_menu';
                }, 5000);
            }
        })
        .catch(error => {
            console.error('Error:', error);
            errorMessage.textContent = error.message;
            errorMessage.style.display = 'block';
            voteMessage.style.display = 'none';
        });
    });
});