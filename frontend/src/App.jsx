import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import './App.css';

const API = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const ApiContext = React.createContext(API);

export default function App() {
  const [companies, setCompanies]         = useState([]);
  const [selectedCompany, setSelected]    = useState(null);
  const [loading, setLoading]             = useState(false);
  const [notification, setNotification]   = useState(null);

  const notify = (msg, type = 'info') => {
    setNotification({ msg, type });
    setTimeout(() => setNotification(null), 4000);
  };

  const fetchCompanies = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/api/companies`);
      setCompanies(data);
      if (data.length > 0 && !selectedCompany) setSelected(data[0]);
    } catch (e) {
      notify('Cannot reach backend. Is the server running on port 8000?', 'error');
    }
  }, [selectedCompany]);

  useEffect(() => { fetchCompanies(); }, []);

  const addCompany = async (name, keywords) => {
    if (!name.trim()) return;
    setLoading(true);
    try {
      await axios.post(`${API}/api/companies`, { name: name.trim(), keywords });
      notify(`Monitoring "${name}" added ✓`, 'success');
      await fetchCompanies();
    } catch (e) {
      notify(e.response?.data?.detail || 'Failed to add company', 'error');
    } finally {
      setLoading(false);
    }
  };

  const deleteCompany = async (id) => {
    try {
      await axios.delete(`${API}/api/companies/${id}`);
      if (selectedCompany?.id === id) setSelected(null);
      await fetchCompanies();
      notify('Company removed.', 'info');
    } catch (e) {
      notify('Failed to remove company', 'error');
    }
  };

  const triggerScrape = async (id) => {
    try {
      await axios.post(`${API}/api/scrape/${id}`);
      notify('Scraping started in background — refresh in ~30s', 'success');
    } catch (e) {
      notify('Failed to trigger scrape', 'error');
    }
  };

  return (
    <ApiContext.Provider value={API}>
      <div className="app-layout">
        <Header />
        {notification && (
          <div className={`notification notification-${notification.type}`}>
            {notification.msg}
          </div>
        )}
        <div className="app-body">
          <Sidebar
            companies={companies}
            selected={selectedCompany}
            onSelect={setSelected}
            onAdd={addCompany}
            onDelete={deleteCompany}
            onScrape={triggerScrape}
            loading={loading}
          />
          <main className="main-content">
            {selectedCompany ? (
              <Dashboard company={selectedCompany} />
            ) : (
              <EmptyState />
            )}
          </main>
        </div>
      </div>
    </ApiContext.Provider>
  );
}

function EmptyState() {
  return (
    <div className="empty-state fade-in">
      <div className="empty-icon">◎</div>
      <h2>No company selected</h2>
      <p>Add a company to monitor in the sidebar, then click <strong>Scrape Now</strong> to collect mentions.</p>
    </div>
  );
}
