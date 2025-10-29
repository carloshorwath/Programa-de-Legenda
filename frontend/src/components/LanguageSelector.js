import React from 'react';

const LanguageSelector = ({ selectedLanguage, onLanguageChange }) => {
  const languages = ["pt", "en", "es", "auto"];

  return (
    <div>
      <label htmlFor="language-selector">Idioma:</label>
      <select id="language-selector" value={selectedLanguage} onChange={(e) => onLanguageChange(e.target.value)}>
        {languages.map((lang) => (
          <option key={lang} value={lang}>
            {lang}
          </option>
        ))}
      </select>
    </div>
  );
};

export default LanguageSelector;
