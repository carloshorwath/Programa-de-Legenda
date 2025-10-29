import React from 'react';

const SilenceDurationInput = ({ minSilence, onMinSilenceChange }) => {
  return (
    <div>
      <label htmlFor="silence-duration">Silêncio mín (s):</label>
      <input
        id="silence-duration"
        type="number"
        step="0.1"
        min="0.3"
        max="3.0"
        value={minSilence}
        onChange={(e) => onMinSilenceChange(parseFloat(e.target.value))}
      />
    </div>
  );
};

export default SilenceDurationInput;
