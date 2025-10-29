import React from 'react';

const TranscriptionButton = ({ onStartTranscription, disabled }) => {
  return (
    <button onClick={onStartTranscription} disabled={disabled}>
      Iniciar Transcrição
    </button>
  );
};

export default TranscriptionButton;
