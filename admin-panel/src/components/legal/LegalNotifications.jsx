import React, { useState, useEffect } from 'react';
import './LegalNotifications.css';

const LegalNotifications = () => {
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [statistics, setStatistics] = useState(null);
  const [selectedNotification, setSelectedNotification] = useState(null);
  const [filterStatus, setFilterStatus] = useState('all');
  const [filterCategory, setFilterCategory] = useState('all');
  const [loading, setLoading] = useState(true);

  const API_BASE = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000';

  useEffect(() => {
    fetchNotifications();
    fetchStatistics();
    
    // Refresh every 30 seconds
    const interval = setInterval(() => {
      fetchNotifications();
      fetchStatistics();
    }, 30000);

    return () => clearInterval(interval);
  }, [filterStatus, filterCategory]);

  const fetchNotifications = async () => {
    try {
      const params = new URLSearchParams();
      if (filterStatus !== 'all') params.append('status', filterStatus);
      if (filterCategory !== 'all') params.append('category', filterCategory);
      
      const response = await fetch(`${API_BASE}/api/legal/notifications/all?${params}`);
      const data = await response.json();
      
      setNotifications(data.notifications || []);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching notifications:', error);
      setLoading(false);
    }
  };

  const fetchStatistics = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/legal/notifications/statistics`);
      const data = await response.json();
      
      setStatistics(data.statistics);
      setUnreadCount(data.statistics?.unread || 0);
    } catch (error) {
      console.error('Error fetching statistics:', error);
    }
  };

  const updateNotificationStatus = async (notificationId, newStatus, notes = null) => {
    try {
      const response = await fetch(
        `${API_BASE}/api/legal/notifications/${notificationId}/status`,
        {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            status: newStatus,
            admin_notes: notes
          })
        }
      );

      if (response.ok) {
        fetchNotifications();
        fetchStatistics();
        if (selectedNotification?.id === notificationId) {
          setSelectedNotification({ ...selectedNotification, status: newStatus });
        }
      }
    } catch (error) {
      console.error('Error updating notification:', error);
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'urgent': return '#dc2626';
      case 'high': return '#f59e0b';
      case 'normal': return '#3b82f6';
      case 'low': return '#10b981';
      default: return '#6b7280';
    }
  };

  const getCategoryIcon = (category) => {
    switch (category) {
      case 'dispute': return '⚖️';
      case 'gst': return '📊';
      case 'compliance': return '📋';
      case 'legal': return '⚖️';
      case 'audit': return '🔍';
      default: return '📧';
    }
  };

  return (
    <div className="legal-notifications-container">
      {/* Header with Statistics */}
      <div className="legal-header">
        <div className="legal-title-section">
          <h1>⚖️ Legal Notifications</h1>
          <p>Monitor and manage legal, compliance, and audit emails</p>
        </div>
        
        {statistics && (
          <div className="legal-stats">
            <div className="stat-card urgent">
              <div className="stat-number">{statistics.unread}</div>
              <div className="stat-label">Unread</div>
            </div>
            <div className="stat-card warning">
              <div className="stat-number">{statistics.in_progress}</div>
              <div className="stat-label">In Progress</div>
            </div>
            <div className="stat-card success">
              <div className="stat-number">{statistics.resolved}</div>
              <div className="stat-label">Resolved</div>
            </div>
            <div className="stat-card info">
              <div className="stat-number">{statistics.total_active}</div>
              <div className="stat-label">Total Active</div>
            </div>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="legal-filters">
        <div className="filter-group">
          <label>Status:</label>
          <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="all">All</option>
            <option value="unread">Unread</option>
            <option value="read">Read</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
          </select>
        </div>

        <div className="filter-group">
          <label>Category:</label>
          <select value={filterCategory} onChange={(e) => setFilterCategory(e.target.value)}>
            <option value="all">All</option>
            <option value="dispute">Dispute</option>
            <option value="gst">GST</option>
            <option value="compliance">Compliance</option>
            <option value="legal">Legal</option>
            <option value="audit">Audit</option>
            <option value="other">Other</option>
          </select>
        </div>

        <button className="refresh-btn" onClick={fetchNotifications}>
          🔄 Refresh
        </button>
      </div>

      {/* Main Content */}
      <div className="legal-content">
        {/* Notifications List */}
        <div className="notifications-list">
          {loading ? (
            <div className="loading">Loading notifications...</div>
          ) : notifications.length === 0 ? (
            <div className="empty-state">
              <span style={{ fontSize: '3rem' }}>📬</span>
              <h3>No Notifications</h3>
              <p>All clear! No legal emails at the moment.</p>
            </div>
          ) : (
            notifications.map((notif) => (
              <div
                key={notif.id}
                className={`notification-card ${notif.status} ${selectedNotification?.id === notif.id ? 'selected' : ''}`}
                onClick={() => setSelectedNotification(notif)}
              >
                <div className="notif-header">
                  <div className="notif-left">
                    <span className="category-icon">{getCategoryIcon(notif.category)}</span>
                    <div className="notif-info">
                      <h3>{notif.subject}</h3>
                      <p className="sender">{notif.sender_name} ({notif.sender_email})</p>
                    </div>
                  </div>
                  <div className="notif-right">
                    <span 
                      className="priority-badge" 
                      style={{ backgroundColor: getPriorityColor(notif.priority) }}
                    >
                      {notif.priority}
                    </span>
                    <span className={`status-badge ${notif.status}`}>
                      {notif.status.replace('_', ' ')}
                    </span>
                  </div>
                </div>
                <div className="notif-meta">
                  <span>📅 {new Date(notif.created_at).toLocaleString()}</span>
                  <span className="notif-id">#{notif.id}</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Detail Panel */}
        {selectedNotification && (
          <div className="notification-detail">
            <div className="detail-header">
              <h2>{getCategoryIcon(selectedNotification.category)} {selectedNotification.subject}</h2>
              <button 
                className="close-detail" 
                onClick={() => setSelectedNotification(null)}
              >
                ✕
              </button>
            </div>

            <div className="detail-section">
              <h4>From</h4>
              <p><strong>{selectedNotification.sender_name}</strong></p>
              <p className="email-link">
                <a href={`mailto:${selectedNotification.sender_email}`}>
                  📧 {selectedNotification.sender_email}
                </a>
              </p>
            </div>

            <div className="detail-section">
              <h4>Message</h4>
              <div className="message-content">
                {selectedNotification.message}
              </div>
            </div>

            <div className="detail-section">
              <h4>Details</h4>
              <div className="detail-grid">
                <div><strong>Notification ID:</strong> {selectedNotification.id}</div>
                <div><strong>Category:</strong> {selectedNotification.category}</div>
                <div><strong>Priority:</strong> <span style={{ color: getPriorityColor(selectedNotification.priority) }}>{selectedNotification.priority}</span></div>
                <div><strong>Status:</strong> {selectedNotification.status}</div>
                <div><strong>Created:</strong> {new Date(selectedNotification.created_at).toLocaleString()}</div>
                {selectedNotification.read_at && (
                  <div><strong>Read:</strong> {new Date(selectedNotification.read_at).toLocaleString()}</div>
                )}
                {selectedNotification.resolved_at && (
                  <div><strong>Resolved:</strong> {new Date(selectedNotification.resolved_at).toLocaleString()}</div>
                )}
              </div>
            </div>

            {selectedNotification.admin_notes && (
              <div className="detail-section">
                <h4>Admin Notes</h4>
                <div className="admin-notes">
                  {selectedNotification.admin_notes}
                </div>
              </div>
            )}

            <div className="detail-actions">
              <h4>Actions</h4>
              <div className="action-buttons">
                {selectedNotification.status === 'unread' && (
                  <button 
                    className="action-btn read"
                    onClick={() => updateNotificationStatus(selectedNotification.id, 'read')}
                  >
                    Mark as Read
                  </button>
                )}
                {(selectedNotification.status === 'unread' || selectedNotification.status === 'read') && (
                  <button 
                    className="action-btn progress"
                    onClick={() => updateNotificationStatus(selectedNotification.id, 'in_progress')}
                  >
                    Start Working
                  </button>
                )}
                {selectedNotification.status !== 'resolved' && (
                  <button 
                    className="action-btn resolved"
                    onClick={() => {
                      const notes = prompt('Add resolution notes (optional):');
                      updateNotificationStatus(selectedNotification.id, 'resolved', notes);
                    }}
                  >
                    Mark as Resolved
                  </button>
                )}
                <a 
                  href={`mailto:${selectedNotification.sender_email}?subject=Re: ${selectedNotification.subject}`}
                  className="action-btn reply"
                >
                  Reply via Email
                </a>
                <a 
                  href="mailto:legal@navigate-india.com"
                  className="action-btn forward"
                >
                  Forward to Legal Team
                </a>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Unread Badge (if any) */}
      {unreadCount > 0 && (
        <div className="unread-badge-float">
          {unreadCount} Unread
        </div>
      )}
    </div>
  );
};

export default LegalNotifications;
