const API_BASE = "http://127.0.0.1:5000";

// ------------------ CREATE AUCTION ------------------
document.getElementById("createAuctionBtn").addEventListener("click", async () => {
  const sellerEmail = localStorage.getItem("userEmail");
  const userType = localStorage.getItem("userType");
  if (!sellerEmail || userType !== "seller") {
    alert("Please login as a seller to create auctions");
    window.location.href = "index.html";
    return;
  }

  const title = document.getElementById("title").value.trim();
  const description = document.getElementById("description").value.trim();
  const category = document.getElementById("category").value;
  const startingPrice = document.getElementById("startingPrice").value;
  const startDate = document.getElementById("startDate").value;
  const endDate = document.getElementById("endDate").value;
  const imageFile = document.getElementById("image").files[0];

  if (!title || !category || !startingPrice || !startDate || !endDate) {
    alert("Please fill all required fields");
    return;
  }

  const formData = new FormData();
  formData.append("seller_email", sellerEmail);
  formData.append("title", title);
  formData.append("description", description);
  formData.append("category", category);
  formData.append("starting_price", startingPrice);
  formData.append("start_date", startDate);
  formData.append("end_date", endDate);
  if (imageFile) formData.append("image", imageFile);

  try {
    const res = await fetch(`${API_BASE}/create_auction`, {
      method: "POST",
      body: formData
    });

    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`Create failed (${res.status}): ${txt}`);
    }

    const data = await res.json();
    if (data.status === "success") {
      alert("Auction created successfully!");
      await loadMyAuctions();
    } else {
      alert(data.message || "Failed to create auction.");
    }
  } catch (err) {
    console.error("Error creating auction:", err);
    alert("Error connecting to server while creating auction.");
  }
});

// ------------------ LOAD MY AUCTIONS ------------------
async function loadMyAuctions() {
  const email = localStorage.getItem("userEmail");
  if (!email) return;

  try {
    const res = await fetch(`${API_BASE}/my_auctions?seller_email=${encodeURIComponent(email)}`);
    if (!res.ok) throw new Error("Failed to fetch auctions");
    const auctions = await res.json();

    renderAuctions(auctions);
  } catch (err) {
    console.error("loadMyAuctions error:", err);
    const container = document.getElementById("myAuctions");
    container.innerHTML = '<div class="empty-state">Error loading auctions.</div>';
  }
}

// ------------------ RENDER AUCTIONS ------------------
function renderAuctions(auctions) {
  const grid = document.getElementById("myAuctions");
  grid.innerHTML = '';
  auctions.forEach(auction => {
    const card = document.createElement('div');
    card.className = 'auction-card';
    card.innerHTML = `
      <div class="auction-card-inner">
        <div class="auction-thumb">
          <img src="${auction.image_path ? API_BASE + '/uploads/' + auction.image_path : 'images/placeholder.png'}" class="auction-img">
        </div>
        <div class="auction-info">
          <h3>${auction.title}</h3>
          <p>Status: ${auction.status}</p>
          <p>Price: ₹${auction.current_price || auction.starting_price}</p>
        </div>
        <div class="auction-actions">
          <button class="editBtn" onclick="editAuction('${auction.auction_id}')">Edit</button>
          <button class="deleteBtn" onclick="deleteAuction('${auction.auction_id}')">Delete</button>
          <button class="startBtn" onclick="startAuction('${auction.auction_id}')">Start</button>
          <button class="viewBtn" onclick="goToAuction('${auction.auction_id}')">View</button>
          ${auction.status === 'ended' ? `
            <button class="viewBtn" onclick="downloadReport('${auction.auction_id}')">
              Download Report (PDF)
            </button>
          ` : ''}
        </div>
      </div>
    `;
    grid.appendChild(card);
  });
}

// ------------------ DOWNLOAD REPORT ------------------
async function downloadReport(auctionId) {
  try {
    const email = localStorage.getItem('userEmail') || '';
    const res = await fetch(`${API_BASE}/api/generate_bill/${encodeURIComponent(auctionId)}?email=${encodeURIComponent(email)}`);
    if (!res.ok) { alert('Could not generate report.'); return; }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Auction_Bill_${auctionId}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (e) {
    console.error('downloadReport error', e);
    alert('Download failed.');
  }
}

// ------------------ OTHER ACTIONS ------------------
function editAuction(id) {
  alert("Edit auction " + id + " (implement this)");
}

async function deleteAuction(id) {
  try {
    const res = await fetch(`${API_BASE}/delete_auction`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ auction_id: id })
    });
    const data = await res.json();
    if (data.status === "success") {
      alert("Auction deleted");
      await loadMyAuctions();
    } else {
      alert(data.message || "Delete failed");
    }
  } catch (err) {
    console.error("deleteAuction error:", err);
    alert("Delete failed");
  }
}

async function startAuction(id) {
  try {
    const res = await fetch(`${API_BASE}/start_auction`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ auction_id: id })
    });
    const data = await res.json();
    if (data.status === "success") {
      alert("Auction started!");
      await loadMyAuctions();
    } else {
      alert(data.message || "Start failed");
    }
  } catch (err) {
    console.error("startAuction error:", err);
    alert("Start failed");
  }
}

function goToAuction(id) {
  window.location.href = `auction.html?auction_id=${id}`;
}

// ------------------ INIT ------------------
document.addEventListener("DOMContentLoaded", () => {
  loadMyAuctions();
});
