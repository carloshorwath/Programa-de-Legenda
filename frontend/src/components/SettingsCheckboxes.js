import React from 'react';

const SettingsCheckboxes = ({ generateSilences, onGenerateSilencesChange, includeWords, onIncludeWordsChange }) => {
  return (
    <div>
      <label>
        <input
          type="checkbox"
          checked={generateSilences}
          onChange={(e) => onGenerateSilencesChange(e.target.checked)}
        />
        Detectar silêncios
      </label>
      <label>
        <input
          type="checkbox"
          checked={includeWords}
          onChange={(e) => onIncludeWordsChange(e.target.checked)}
        />
        Incluir palavras
      </label>
    </div>
  );
};

export default SettingsCheckboxes;
