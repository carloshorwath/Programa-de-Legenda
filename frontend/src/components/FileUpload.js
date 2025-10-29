import React from 'react';

const FileUpload = ({ onFileSelect }) => {
  const handleFileChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      onFileSelect(file);
    }
  };

  return (
    <div>
      <label htmlFor="file-upload">Selecionar arquivo:</label>
      <input id="file-upload" type="file" onChange={handleFileChange} />
    </div>
  );
};

export default FileUpload;
