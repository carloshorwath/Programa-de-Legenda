import React from 'react';

const ProgressBar = ({ inProgress }) => {
  return inProgress ? <progress /> : null;
};

export default ProgressBar;
