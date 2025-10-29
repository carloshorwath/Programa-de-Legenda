import React from 'react';

const DownloadLinks = ({ links }) => {
  if (!links) {
    return null;
  }

  return (
    <div>
      <h3>Downloads:</h3>
      <ul>
        {Object.entries(links).map(([key, value]) => (
          <li key={key}>
            <a href={`http://localhost:5000${value}`} download>
              {key}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
};

export default DownloadLinks;
