// Configuration for API endpoints
// Uses HTTPS for all connections

const getApiBaseUrl = () => {
  const host = window.location.hostname;
  const protocol = window.location.protocol; // 'http:' or 'https:'
  
  // Always use HTTPS
  const useProtocol = 'https';
  
  return `${useProtocol}://${host}`;
};

export const API_BASE_URL = getApiBaseUrl();
export const SOCKET_URL = `${API_BASE_URL}:3001`;
export const FLASK_URL = `${API_BASE_URL}:5000`;

// Export for debugging
console.log('API Configuration:', {
  API_BASE_URL,
  SOCKET_URL,
  FLASK_URL,
  currentHost: window.location.hostname,
  protocol: window.location.protocol
});

