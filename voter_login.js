document.addEventListener('DOMContentLoaded', function() {
    const voterLoginForm = document.getElementById('voterLoginForm');
    const sendOtpBtn = document.getElementById('sendOtpBtn');
    const otpSection = document.getElementById('otpSection');
    const timerDisplay = document.getElementById('timer');
    const successMessage = document.getElementById('success-message');
    const errorMessage = document.getElementById('error-message');
    
    let timeLeft = 300; // 5 minutes in seconds
    let timerId = null;

    function showMessage(message, isError = false) {
        if (isError) {
            errorMessage.textContent = message;
            errorMessage.style.display = 'block';
            successMessage.style.display = 'none';
        } else {
            successMessage.textContent = message;
            successMessage.style.display = 'block';
            errorMessage.style.display = 'none';
        }
    }

    function startTimer() {
        timeLeft = 300;
        if (timerId) clearInterval(timerId);
        
        timerId = setInterval(() => {
            timeLeft--;
            const minutes = Math.floor(timeLeft / 60);
            const seconds = timeLeft % 60;
            timerDisplay.textContent = `Time remaining: ${minutes}:${seconds.toString().padStart(2, '0')}`;
            
            if (timeLeft <= 0) {
                clearInterval(timerId);
                showMessage('OTP expired. Please request a new one.', true);
                otpSection.style.display = 'none';
                sendOtpBtn.disabled = false;
            }
        }, 1000);
    }

    sendOtpBtn.addEventListener('click', function() {
        const voterId = document.getElementById('voterId').value;
        
        if (!voterId) {
            showMessage('Please enter your Voter ID', true);
            return;
        }

        sendOtpBtn.disabled = true;
        
        fetch('/send_otp', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ voter_id: voterId })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showMessage('OTP sent successfully. Please check your email.');
                otpSection.style.display = 'block';
                startTimer();
            } else {
                showMessage(data.message, true);
                sendOtpBtn.disabled = false;
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showMessage('Error sending OTP. Please try again.', true);
            sendOtpBtn.disabled = false;
        });
    });

    voterLoginForm.addEventListener('submit', function(event) {
        event.preventDefault();
        
        const voterId = document.getElementById('voterId').value;
        const otp = document.getElementById('otp').value;

        if (!otp) {
            showMessage('Please enter the OTP', true);
            return;
        }

        fetch('/verify_otp', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ voter_id: voterId, otp: otp })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showMessage('OTP verified successfully. Redirecting...');
                clearInterval(timerId);
                setTimeout(() => {
                    window.location.href = '/cast_vote_page';
                }, 2000);
            } else {
                showMessage(data.message, true);
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showMessage('Error verifying OTP. Please try again.', true);
        });
    });
});

// Add this script in voter_login.html or voter_login.js

document.getElementById("voterLoginForm").addEventListener("submit", function(event) {
    event.preventDefault(); // Prevent default form submission

    let voterId = document.getElementById("voterId").value;
    let otp = document.getElementById("otp").value;

    fetch("/verify_otp", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ voter_id: voterId, otp: otp })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = "/voter_menu"; // Redirect to voter menu on success
        } else {
            document.getElementById("error-message").innerText = data.message;
            document.getElementById("error-message").style.display = "block";
        }
    })
    .catch(error => {
        console.error("Error:", error);
    });
});
