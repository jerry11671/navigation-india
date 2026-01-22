const API_BASE = 'http://localhost:8055';
let sessionData = null;
let sessionTimer = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  setupEventListeners();
});

function setupEventListeners() {
  document.getElementById('request-otp-btn').addEventListener('click', requestOTP);
  document.getElementById('verify-otp-btn').addEventListener('click', verifyOTP);
  document.getElementById('logout-btn').addEventListener('click', logout);
  document.getElementById('submit-refund-btn').addEventListener('click', openRefundModal);
  document.getElementById('submit-refund-confirm').addEventListener('click', submitRefund);
  document.getElementById('refund-amount').addEventListener('input', updateAmountInfo);
}

async function requestOTP() {
  const identifier = document.getElementById('customer-identifier').value.trim();
  
  if (!identifier) {
    alert('Please enter customer ID or phone number');
    return;
  }

  try {
    const response = await fetch(`${API_BASE}/support/generate-otp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        customer_identifier: identifier,
        agent_id: 1,  // Get from auth context
        agent_level: 1
      })
    });

    const data = await response.json();

    if (data.success) {
      document.getElementById('otp-section').classList.remove('hidden');
      document.getElementById('request-otp-btn').disabled = true;
      alert('✓ OTP sent to customer\'s Navigate app');
    } else {
      alert('Failed to send OTP: ' + data.error);
    }
  } catch (error) {
    console.error('OTP request error:', error);
    alert('Error requesting OTP');
  }
}

async function verifyOTP() {
  const identifier = document.getElementById('customer-identifier').value.trim();
  const otp = document.getElementById('otp-input').value.trim();

  if (!otp || otp.length !== 6) {
    alert('Please enter 6-digit OTP');
    return;
  }

  try {
    const response = await fetch(`${API_BASE}/support/verify-otp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        customer_identifier: identifier,
        otp_code: otp,
        agent_id: 1,
        agent_level: 1
      })
    });

    const data = await response.json();

    if (data.success && data.session_id) {
      sessionData = data;
      startSession(data);
    } else {
      alert('Invalid OTP: ' + (data.error || 'Please try again'));
    }
  } catch (error) {
    console.error('OTP verification error:', error);
    alert('Error verifying OTP');
  }
}

function startSession(data) {
  // Switch to dashboard
  document.getElementById('login-screen').classList.remove('active');
  document.getElementById('dashboard-screen').classList.add('screen', 'active');

  // Start 30-minute timer
  startSessionTimer(30 * 60);

  // Load customer data
  loadCustomerData();
}

function startSessionTimer(seconds) {
  let remaining = seconds;
  
  sessionTimer = setInterval(() => {
    remaining--;
    
    const minutes = Math.floor(remaining / 60);
    const secs = remaining % 60;
    document.getElementById('session-timer').textContent = 
      `${minutes}:${secs.toString().padStart(2, '0')}`;

    if (remaining <= 0) {
      clearInterval(sessionTimer);
      alert('Session expired. Please re-authenticate.');
      logout();
    }
  }, 1000);
}

async function loadCustomerData() {
  try {
    const response = await fetch(`${API_BASE}/support/customer-profile`, {
      headers: {
        'Authorization': `Bearer ${sessionData.session_id}`,
        'X-Agent-ID': '1'
      }
    });

    const data = await response.json();

    if (data.success) {
      displayCustomerInfo(data.customer);
      loadRides(data.customer.id);
      loadTransactions(data.customer.id);
    }
  } catch (error) {
    console.error('Error loading customer data:', error);
  }
}

function displayCustomerInfo(customer) {
  document.getElementById('customer-name').textContent = customer.name;
  document.getElementById('customer-id').textContent = `ID: ${customer.id}`;
  document.getElementById('customer-phone').textContent = customer.phone;
  document.getElementById('customer-email').textContent = customer.email || 'Not provided';
  document.getElementById('wallet-balance').textContent = `₹${customer.wallet_balance?.toFixed(2) || '0.00'}`;
  
  const goldStatus = customer.gold_premium_status || 'NONE';
  const goldElement = document.getElementById('gold-status');
  goldElement.textContent = goldStatus;
  goldElement.className = 'info-value ' + (goldStatus === 'ACTIVE' ? 'status-active' : 'status-none');
}

async function loadRides(customerId) {
  try {
    const response = await fetch(`${API_BASE}/support/customer-rides/${customerId}`, {
      headers: {
        'Authorization': `Bearer ${sessionData.session_id}`,
        'X-Agent-ID': '1'
      }
    });

    const data = await response.json();
    const ridesContainer = document.getElementById('rides-list');
    
    if (data.rides && data.rides.length > 0) {
      ridesContainer.innerHTML = data.rides.map(ride => `
        <div class="ride-card">
          <div class="ride-header">
            <span class="ride-id">#${ride.id}</span>
            <span class="ride-status ${ride.status.toLowerCase()}">${ride.status}</span>
          </div>
          <div class="ride-details">
            <div class="ride-row">
              <strong>From:</strong> ${ride.pickup_address || 'N/A'}
            </div>
            <div class="ride-row">
              <strong>To:</strong> ${ride.dropoff_address || 'N/A'}
            </div>
            <div class="ride-row">
              <strong>Fare:</strong> ₹${ride.fare?.toFixed(2) || '0.00'}
            </div>
            <div class="ride-row">
              <strong>Date:</strong> ${new Date(ride.created_at).toLocaleString('en-IN')}
            </div>
          </div>
        </div>
      `).join('');
    } else {
      ridesContainer.innerHTML = '<div class="no-data">No rides found</div>';
    }
  } catch (error) {
    console.error('Error loading rides:', error);
    document.getElementById('rides-list').innerHTML = '<div class="error">Failed to load rides</div>';
  }
}

async function loadTransactions(customerId) {
  try {
    const response = await fetch(`${API_BASE}/support/customer-transactions/${customerId}`, {
      headers: {
        'Authorization': `Bearer ${sessionData.session_id}`,
        'X-Agent-ID': '1'
      }
    });

    const data = await response.json();
    const txContainer = document.getElementById('transactions-list');
    
    if (data.transactions && data.transactions.length > 0) {
      txContainer.innerHTML = data.transactions.map(tx => `
        <div class="transaction-item">
          <div class="tx-info">
            <div class="tx-type">${tx.type}</div>
            <div class="tx-date">${new Date(tx.created_at).toLocaleString('en-IN')}</div>
          </div>
          <div class="tx-amount ${tx.amount >= 0 ? 'credit' : 'debit'}">
            ${tx.amount >= 0 ? '+' : ''}₹${Math.abs(tx.amount).toFixed(2)}
          </div>
        </div>
      `).join('');
    } else {
      txContainer.innerHTML = '<div class="no-data">No transactions found</div>';
    }
  } catch (error) {
    console.error('Error loading transactions:', error);
    document.getElementById('transactions-list').innerHTML = '<div class="error">Failed to load transactions</div>';
  }
}

function openRefundModal() {
  document.getElementById('refund-modal').classList.remove('hidden');
}

function closeRefundModal() {
  document.getElementById('refund-modal').classList.add('hidden');
  clearRefundForm();
}

function clearRefundForm() {
  document.getElementById('refund-ride-id').value = '';
  document.getElementById('refund-amount').value = '';
  document.getElementById('refund-type').value = 'RIDE_CANCELLATION';
  document.getElementById('refund-reason').value = '';
  document.getElementById('refund-evidence').value = '';
  document.getElementById('amount-info').textContent = '';
}

function updateAmountInfo() {
  const amount = parseFloat(document.getElementById('refund-amount').value) || 0;
  const infoElement = document.getElementById('amount-info');
  
  if (amount < 400) {
    infoElement.textContent = '✓ Will be auto-approved to wallet';
    infoElement.className = 'amount-info auto';
  } else if (amount <= 1000) {
    infoElement.textContent = '⚠ Requires Admin Level 3 approval';
    infoElement.className = 'amount-info level3';
  } else {
    infoElement.textContent = '🔒 Requires Admin Level 4 approval';
    infoElement.className = 'amount-info level4';
  }
}

async function submitRefund() {
  const rideId = document.getElementById('refund-ride-id').value.trim();
  const amount = parseFloat(document.getElementById('refund-amount').value);
  const type = document.getElementById('refund-type').value;
  const reason = document.getElementById('refund-reason').value.trim();
  const evidenceText = document.getElementById('refund-evidence').value.trim();

  if (!amount || amount <= 0) {
    alert('Please enter valid refund amount');
    return;
  }

  if (!reason) {
    alert('Please provide detailed reason for refund');
    return;
  }

  let evidence = {};
  if (evidenceText) {
    try {
      evidence = JSON.parse(evidenceText);
    } catch (e) {
      alert('Invalid JSON in evidence field');
      return;
    }
  }

  try {
    const response = await fetch(`${API_BASE}/support/submit-refund`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${sessionData.session_id}`,
        'X-Agent-ID': '1'
      },
      body: JSON.stringify({
        customer_id: sessionData.customer_id,
        ride_id: rideId || null,
        amount: amount,
        refund_type: type,
        reason: reason,
        evidence: evidence,
        agent_id: 1,
        agent_level: 1
      })
    });

    const data = await response.json();

    if (data.success) {
      alert('✓ Refund request submitted successfully\nRequest ID: ' + data.request_id);
      closeRefundModal();
    } else {
      alert('Failed to submit refund: ' + (data.error || 'Unknown error'));
    }
  } catch (error) {
    console.error('Refund submission error:', error);
    alert('Error submitting refund request');
  }
}

function logout() {
  if (sessionTimer) {
    clearInterval(sessionTimer);
  }
  
  sessionData = null;
  
  document.getElementById('dashboard-screen').classList.remove('active');
  document.getElementById('login-screen').classList.add('active');
  
  document.getElementById('customer-identifier').value = '';
  document.getElementById('otp-input').value = '';
  document.getElementById('otp-section').classList.add('hidden');
  document.getElementById('request-otp-btn').disabled = false;
}
