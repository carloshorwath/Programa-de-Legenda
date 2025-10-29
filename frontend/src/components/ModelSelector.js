import React from 'react';

const ModelSelector = ({ selectedModel, onModelChange }) => {
  const models = ["tiny", "base", "small", "medium", "large-v2", "large-v3"];

  return (
    <div>
      <label htmlFor="model-selector">Modelo:</label>
      <select id="model-selector" value={selectedModel} onChange={(e) => onModelChange(e.target.value)}>
        {models.map((model) => (
          <option key={model} value={model}>
            {model}
          </option>
        ))}
      </select>
    </div>
  );
};

export default ModelSelector;
