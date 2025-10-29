import React, { useRef, useEffect } from 'react';

const LogDisplay = ({ log }) => {
  const logEl = useRef(null);

  useEffect(() => {
    if (logEl.current) {
      logEl.current.scrollTop = logEl.current.scrollHeight;
    }
  }, [log]);

  return (
    <div style={{ height: '200px', overflowY: 'scroll', border: '1px solid #ccc', padding: '10px' }}>
      <pre ref={logEl}>{log}</pre>
    </div>
  );
};

export default LogDisplay;
