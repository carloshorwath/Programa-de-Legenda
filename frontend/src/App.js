import React, { useState } from 'react';
import './App.css';
import FileUpload from './components/FileUpload';
import ModelSelector from './components/ModelSelector';
import LanguageSelector from './components/LanguageSelector';
import SilenceDurationInput from './components/SilenceDurationInput';
import SettingsCheckboxes from './components/SettingsCheckboxes';
import TranscriptionButton from './components/TranscriptionButton';
import ProgressBar from './components/ProgressBar';
import LogDisplay from './components/LogDisplay';
import DownloadLinks from './components/DownloadLinks';

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedModel, setSelectedModel] = useState('small');
  const [selectedLanguage, setSelectedLanguage] = useState('pt');
  const [minSilence, setMinSilence] = useState(0.5);
  const [generateSilences, setGenerateSilences] = useState(true);
  const [includeWords, setIncludeWords] = useState(true);
  const [inProgress, setInProgress] = useState(false);
  const [log, setLog] = useState('');
  const [downloadLinks, setDownloadLinks] = useState(null);

  const handleFileSelect = (file) => {
    setSelectedFile(file);
    setLog(`Arquivo selecionado: ${file.name}\n`);
    setDownloadLinks(null);
  };

  const handleStartTranscription = async () => {
    if (!selectedFile) {
      setLog(log + 'Nenhum arquivo selecionado.\n');
      return;
    }

    setInProgress(true);
    setLog(log + 'Iniciando transcrição...\n');
    setDownloadLinks(null);

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('model', selectedModel);
    formData.append('language', selectedLanguage);
    formData.append('min_silence_duration', minSilence);
    formData.append('generate_silences', generateSilences);
    formData.append('include_words', includeWords);

    try {
      const response = await fetch('http://localhost:5000/transcribe', {
        method: 'POST',
        body: formData,
      });

      const result = await response.json();

      if (response.ok) {
        setLog(log + 'Transcrição concluída com sucesso!\n');
        setLog(log + JSON.stringify(result, null, 2));
        setDownloadLinks(result.download_links);
      } else {
        setLog(log + `Erro na transcrição: ${result.error}\n`);
      }
    } catch (error) {
      setLog(log + `Erro na comunicação com o servidor: ${error}\n`);
    } finally {
      setInProgress(false);
    }
  };

  return (
    <div className="App">
      <h1>Transcrição de Áudio e Vídeo</h1>
      <FileUpload onFileSelect={handleFileSelect} />
      <ModelSelector selectedModel={selectedModel} onModelChange={setSelectedModel} />
      <LanguageSelector selectedLanguage={selectedLanguage} onLanguageChange={setSelectedLanguage} />
      <SilenceDurationInput minSilence={minSilence} onMinSilenceChange={setMinSilence} />
      <SettingsCheckboxes
        generateSilences={generateSilences}
        onGenerateSilencesChange={setGenerateSilences}
        includeWords={includeWords}
        onIncludeWordsChange={setIncludeWords}
      />
      <TranscriptionButton onStartTranscription={handleStartTranscription} disabled={!selectedFile || inProgress} />
      <ProgressBar inProgress={inProgress} />
      <LogDisplay log={log} />
      <DownloadLinks links={downloadLinks} />
    </div>
  );
}

export default App;
