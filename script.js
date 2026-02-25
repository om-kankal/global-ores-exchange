
document.addEventListener("DOMContentLoaded", () => {
  // modal elements
  const registerBtn = document.getElementById("registerBtn");
  const signinBtn = document.getElementById("signinBtn");
  const signoutBtn = document.getElementById("signoutBtn");

  const registerModal = document.getElementById("registerModal");
  const signinModal = document.getElementById("signinModal");
  const closeBtns = document.querySelectorAll(".close");

  const becomeSellerBtn = document.getElementById("becomeSeller");

function openSignInModal() {
    if (!signinModal) return;
    signinModal.style.display = "flex";
    document.getElementById("sellerRadio").checked = true;

}

// Apply same functionality to both buttons
if (signinBtn) signinBtn.addEventListener("click", openSignInModal);
if (becomeSellerBtn) becomeSellerBtn.addEventListener("click", openSignInModal);




  // Open/close modals
  registerBtn && (registerBtn.onclick = () => registerModal.style.display = "flex");
  signinBtn && (signinBtn.onclick = () => signinModal.style.display = "flex");
  closeBtns.forEach(btn => btn.onclick = () => { registerModal.style.display = "none"; signinModal.style.display = "none"; });

  // Password validation
  function validatePassword(password) {
    const minLength = password.length >= 8;
    const hasNumber = /\d/.test(password);
    const hasSpecial = /[!@#$%^&*(),.?":{}|<>]/.test(password);
    return minLength && hasNumber && hasSpecial;
  }

  // Register
  document.getElementById("registerSubmit").onclick = async () => {
    const name = document.getElementById("regName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const password = document.getElementById("regPassword").value;
    const userType = document.getElementById("regType").value;

    if (!validatePassword(password)) {
      alert("Password must be at least 8 characters, include a number and a special character.");
      return;
    }

    try {
      const res = await fetch("http://127.0.0.1:5000/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password, user_type: userType })
      });

      const result = await res.json();
      alert(result.message || "Server responded.");

      if (res.ok && result.status === "success") {
        // Do NOT store password. Only store email and user type if you want a lightweight "remember me"
        localStorage.setItem("userEmail", email);
        localStorage.setItem("userType", userType);
        registerModal.style.display = "none";
      }
    } catch (err) {
      console.error("Registration error:", err);
      alert("Could not reach server.");
    }
  };

  // Login
  document.getElementById("loginSubmit").onclick = async () => {
    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;
    const userTypeRadio = document.querySelector('input[name="loginUserType"]:checked');
    const user_type = userTypeRadio ? userTypeRadio.value : null;

    if (!user_type) { alert("Please select Buyer or Seller"); return; }

    try {
      const res = await fetch("http://127.0.0.1:5000/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, user_type })
      });

      const contentType = res.headers.get("content-type") || "";
      if (!contentType.includes("application/json")) {
        throw new Error("Server did not return JSON");
      }

      const result = await res.json();
      alert(result.message || "Server responded.");

      if (res.ok && result.status === "success") {
    // Store user info
    localStorage.setItem("userEmail", email);
    localStorage.setItem("userType", user_type);

    // Redirect based on user type
    if (user_type === "seller") {
        window.location.href = "seller_dashboard.html";
    } else {
        window.location.href = "buyer_dashboard.html";
    }
}
    } catch (err) {
      console.error("Login error:", err);
      alert("Error connecting to server");
    }
  };

  


  // Sign out
  signoutBtn.onclick = () => {
    localStorage.removeItem("userEmail");
    localStorage.removeItem("userType");
    document.getElementById("auth-area").style.display = "flex";
    signoutBtn.style.display = "none";
    alert("Signed Out");
  };

  // OPTIONAL: update UI if already logged in
  const storedEmail = localStorage.getItem("userEmail");
  if (storedEmail) {
    document.getElementById("auth-area").style.display = "none";
    signoutBtn.style.display = "inline-block";
  }
});
