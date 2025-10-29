import os
import sys
import json
import time
import argparse
from typing import Optional, List, Dict

# --- Correção do Conflito OpenMP ---
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

try:
    from faster_whisper import WhisperModel
    import torch
    TORCH_AVAILABLE = True
    CUDA_AVAILABLE = torch.cuda.is_available()
except ImportError:
    TORCH_AVAILABLE = False
    CUDA_AVAILABLE = False

# Importação condicional do Tkinter
try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
    import threading
    import queue
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False


class TranscriptionEngine:
    """Motor de transcrição (sem dependência de GUI)."""

    MODELS = ["tiny", "base", "small", "medium", "large-v2", "large-v3"]

    def __init__(
        self,
        model_size: str = "small",
        use_gpu: bool = True,
        language: Optional[str] = None,
        min_silence_duration: float = 0.5
    ):
        self.model_size = model_size
        self.use_gpu = use_gpu and CUDA_AVAILABLE
        self.language = language
        self.min_silence_duration = min_silence_duration
        self.model = None

    def _load_model(self):
        """Carrega o modelo Whisper sob demanda."""
        if self.model is None:
            device = "cuda" if self.use_gpu else "cpu"
            compute_type = "float16" if self.use_gpu else "int8"

            print(f"Carregando modelo '{self.model_size}' em '{device}'...")
            self.model = WhisperModel(self.model_size, device=device, compute_type=compute_type)
            print("Modelo carregado com sucesso.")

    def _detect_silences(self, segments: List[Dict], total_duration: float) -> List[Dict]:
        """Detecta silêncios entre segmentos de fala."""
        silences = []

        if segments and segments[0]['start'] >= self.min_silence_duration:
            silences.append({
                'start': 0.0,
                'end': round(segments[0]['start'], 3),
                'duration': round(segments[0]['start'], 3)
            })

        for i in range(len(segments) - 1):
            current_end = segments[i]['end']
            next_start = segments[i + 1]['start']
            gap = next_start - current_end

            if gap >= self.min_silence_duration:
                silences.append({
                    'start': round(current_end, 3),
                    'end': round(next_start, 3),
                    'duration': round(gap, 3)
                })

        if segments:
            last_end = segments[-1]['end']
            final_gap = total_duration - last_end

            if final_gap >= self.min_silence_duration:
                silences.append({
                    'start': round(last_end, 3),
                    'end': round(total_duration, 3),
                    'duration': round(final_gap, 3)
                })

        return silences

    def transcribe(
        self,
        audio_path: str,
        output_dir: Optional[str] = None,
        generate_silences: bool = True,
        include_words: bool = True,
        progress_callback=None
    ) -> Dict:
        """Transcreve um arquivo de áudio/vídeo."""
        self._load_model()

        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Arquivo não encontrado: {audio_path}")

        if output_dir is None:
            output_dir = os.path.dirname(audio_path) or "."
        os.makedirs(output_dir, exist_ok=True)

        if progress_callback:
            progress_callback("Iniciando transcrição...")

        print(f"\nTranscrevendo: {os.path.basename(audio_path)}")

        start_time = time.time()

        segments, info = self.model.transcribe(
            audio_path,
            word_timestamps=include_words,
            language=self.language
        )

        if progress_callback:
            progress_callback("Processando segmentos...")

        all_words = []
        all_segments = []

        for segment in segments:
            segment_data = {
                "text": segment.text.strip(),
                "start": round(segment.start, 3),
                "end": round(segment.end, 3)
            }
            all_segments.append(segment_data)

            if include_words and hasattr(segment, 'words') and segment.words:
                for word in segment.words:
                    word_data = {
                        "word": word.word.strip(),
                        "start": round(word.start, 3),
                        "end": round(word.end, 3)
                    }
                    all_words.append(word_data)

        processing_time = time.time() - start_time

        if progress_callback:
            progress_callback(f"Detectando silêncios...")

        silences = []
        if generate_silences:
            silences = self._detect_silences(all_segments, info.duration)

        result = {
            "file": os.path.basename(audio_path),
            "language": info.language,
            "language_probability": round(info.language_probability, 3),
            "duration": round(info.duration, 2),
            "processing_time": round(processing_time, 2),
            "segments": all_segments
        }

        if include_words:
            result["words"] = all_words

        if generate_silences and silences:
            result["silences"] = silences
            result["silence_stats"] = {
                "total_silences": len(silences),
                "total_silence_duration": round(sum(s['duration'] for s in silences), 2),
                "silence_percentage": round((sum(s['duration'] for s in silences) / info.duration) * 100, 2),
                "longest_silence": round(max(s['duration'] for s in silences), 2) if silences else 0,
                "avg_silence_duration": round(sum(s['duration'] for s in silences) / len(silences), 2) if silences else 0
            }

        if progress_callback:
            progress_callback("Salvando arquivos...")

        base_filename = os.path.splitext(os.path.basename(audio_path))[0]

        json_path = os.path.join(output_dir, f"{base_filename}_transcription.json")
        self._save_json(result, json_path)

        srt_path = os.path.join(output_dir, f"{base_filename}.srt")
        self._save_srt(all_segments, srt_path)

        if generate_silences and silences:
            silences_path = os.path.join(output_dir, f"{base_filename}_silences.json")
            self._save_silences_file(silences, result.get("silence_stats", {}), silences_path)

        if progress_callback:
            progress_callback("Concluído!")

        return result

    def _save_json(self, data: Dict, filepath: str):
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _save_silences_file(self, silences: List[Dict], stats: Dict, filepath: str):
        data = {
            "statistics": stats,
            "silences": silences,
            "ffmpeg_cuts": self._generate_silence_cuts(silences)
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _generate_silence_cuts(self, silences: List[Dict]) -> List[Dict]:
        cuts = []
        for i, silence in enumerate(silences):
            if silence['duration'] > 1.0:
                cuts.append({
                    "cut_number": i + 1,
                    "start": silence['start'],
                    "end": silence['end'],
                    "duration": silence['duration'],
                    "suggestion": "cortar" if silence['duration'] > 2.0 else "reduzir"
                })
        return cuts

    def _save_srt(self, segments: List[Dict], filepath: str):
        with open(filepath, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(segments, start=1):
                f.write(f"{i}\n")
                start_time = self._format_timestamp(segment['start'])
                end_time = self._format_timestamp(segment['end'])
                f.write(f"{start_time} --> {end_time}\n")
                f.write(f"{segment['text']}\n\n")

    def _format_timestamp(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


class WhisperGUI:
    """Interface gráfica (opcional)."""

    def __init__(self, root):
        self.root = root
        self.root.title("Transcrição com Silêncios - Versão Híbrida")
        self.root.geometry("750x700")

        self.selected_file_path = tk.StringVar()
        self.selected_model = tk.StringVar(value="small")
        self.selected_language = tk.StringVar(value="pt")
        self.min_silence = tk.DoubleVar(value=0.5)
        self.generate_silences = tk.BooleanVar(value=True)
        self.include_words = tk.BooleanVar(value=True)

        self.message_queue = queue.Queue()
        self.processing = False

        self._create_widgets()
        self._process_queue()

    def _create_widgets(self):
        # Frame de seleção de arquivo
        file_frame = ttk.LabelFrame(self.root, text="Arquivo de Mídia", padding=10)
        file_frame.pack(fill="x", padx=10, pady=5)

        ttk.Entry(file_frame, textvariable=self.selected_file_path, width=60).pack(side="left", padx=5)
        ttk.Button(file_frame, text="Selecionar", command=self._select_file).pack(side="left")

        # Frame de configurações
        config_frame = ttk.LabelFrame(self.root, text="Configurações", padding=10)
        config_frame.pack(fill="x", padx=10, pady=5)

        # Modelo
        ttk.Label(config_frame, text="Modelo:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        model_combo = ttk.Combobox(config_frame, textvariable=self.selected_model,
                                   values=TranscriptionEngine.MODELS, state="readonly", width=15)
        model_combo.grid(row=0, column=1, sticky="w", padx=5, pady=2)

        # Idioma
        ttk.Label(config_frame, text="Idioma:").grid(row=0, column=2, sticky="w", padx=5, pady=2)
        lang_combo = ttk.Combobox(config_frame, textvariable=self.selected_language,
                                  values=["pt", "en", "es", "auto"], state="readonly", width=10)
        lang_combo.grid(row=0, column=3, sticky="w", padx=5, pady=2)

        # Silêncio mínimo
        ttk.Label(config_frame, text="Silêncio mín (s):").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        ttk.Spinbox(config_frame, from_=0.3, to=3.0, increment=0.1,
                    textvariable=self.min_silence, width=10).grid(row=1, column=1, sticky="w", padx=5, pady=2)

        # Checkboxes
        ttk.Checkbutton(config_frame, text="Detectar silêncios",
                        variable=self.generate_silences).grid(row=1, column=2, columnspan=2, sticky="w", padx=5, pady=2)
        ttk.Checkbutton(config_frame, text="Incluir palavras",
                        variable=self.include_words).grid(row=2, column=0, columnspan=2, sticky="w", padx=5, pady=2)

        # Informações GPU/CPU
        info_frame = ttk.Frame(self.root)
        info_frame.pack(fill="x", padx=10, pady=5)

        device_text = "GPU Disponível ✅" if CUDA_AVAILABLE else "CPU Apenas ⚠️"
        ttk.Label(info_frame, text=device_text, foreground="green" if CUDA_AVAILABLE else "orange").pack()

        # Botão de transcrição
        self.start_button = ttk.Button(self.root, text="Iniciar Transcrição",
                                       command=self._start_transcription)
        self.start_button.pack(pady=10)

        # Barra de progresso
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(fill="x", padx=10, pady=5)

        # Log
        log_frame = ttk.LabelFrame(self.root, text="Log", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state='disabled')
        self.log_text.pack(fill="both", expand=True)

    def _log(self, message):
        self.log_text.configure(state='normal')
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state='disabled')

    def _select_file(self):
        filename = filedialog.askopenfilename(
            title="Selecione um arquivo de áudio ou vídeo",
            filetypes=[
                ("Arquivos de mídia", "*.mp4 *.mp3 *.wav *.mkv *.avi *.m4a *.flac"),
                ("Todos os arquivos", "*.*")
            ]
        )
        if filename:
            self.selected_file_path.set(filename)
            self._log(f"Arquivo selecionado: {filename}")

    def _start_transcription(self):
        if self.processing:
            messagebox.showwarning("Aviso", "Já existe uma transcrição em andamento!")
            return

        file_path = self.selected_file_path.get()
        if not file_path:
            messagebox.showerror("Erro", "Selecione um arquivo primeiro!")
            return

        if not os.path.exists(file_path):
            messagebox.showerror("Erro", "Arquivo não encontrado!")
            return

        self.processing = True
        self.start_button.configure(state='disabled')
        self.progress.start()

        thread = threading.Thread(target=self._run_transcription_thread, daemon=True)
        thread.start()

    def _run_transcription_thread(self):
        try:
            file_path = self.selected_file_path.get()
            model = self.selected_model.get()
            language = self.selected_language.get() if self.selected_language.get() != "auto" else None

            def progress_callback(msg):
                self.message_queue.put(('log', msg))

            self.message_queue.put(('log', '='*60))
            self.message_queue.put(('log', 'Iniciando transcrição...'))

            engine = TranscriptionEngine(
                model_size=model,
                use_gpu=True,
                language=language,
                min_silence_duration=self.min_silence.get()
            )

            result = engine.transcribe(
                file_path,
                generate_silences=self.generate_silences.get(),
                include_words=self.include_words.get(),
                progress_callback=progress_callback
            )

            self.message_queue.put(('log', '='*60))
            self.message_queue.put(('log', f"✅ Transcrição concluída!"))
            self.message_queue.put(('log', f"Idioma: {result['language']}"))
            self.message_queue.put(('log', f"Duração: {result['duration']}s"))
            if 'words' in result:
                self.message_queue.put(('log', f"Palavras: {len(result['words'])}"))
            self.message_queue.put(('log', f"Segmentos: {len(result['segments'])}"))
            if 'silences' in result:
                self.message_queue.put(('log', f"Silêncios: {len(result['silences'])}"))
            self.message_queue.put(('log', '='*60))

            self.message_queue.put(('success', 'Transcrição concluída com sucesso!'))

        except Exception as e:
            self.message_queue.put(('error', str(e)))
        finally:
            self.message_queue.put(('done', None))

    def _process_queue(self):
        try:
            while True:
                msg_type, data = self.message_queue.get_nowait()

                if msg_type == 'log':
                    self._log(data)
                elif msg_type == 'success':
                    messagebox.showinfo("Sucesso", data)
                elif msg_type == 'error':
                    messagebox.showerror("Erro", data)
                    self._log(f"❌ Erro: {data}")
                elif msg_type == 'done':
                    self.processing = False
                    self.start_button.configure(state='normal')
                    self.progress.stop()

        except queue.Empty:
            pass
        finally:
            self.root.after(100, self._process_queue)


def cli_mode():
    """Modo linha de comando."""
    parser = argparse.ArgumentParser(description="Transcrição com detecção de silêncios")

    parser.add_argument("input_file", nargs='?', help="Arquivo de áudio/vídeo")
    parser.add_argument("-m", "--model", choices=TranscriptionEngine.MODELS, default="small")
    parser.add_argument("-l", "--language", default=None)
    parser.add_argument("--no-gpu", action="store_true")
    parser.add_argument("-o", "--output", default=None)
    parser.add_argument("--no-silences", action="store_true")
    parser.add_argument("--no-words", action="store_true")
    parser.add_argument("--min-silence", type=float, default=0.5)
    parser.add_argument("--gui", action="store_true", help="Abrir interface gráfica")

    args = parser.parse_args()

    # Se --gui ou nenhum argumento, abrir GUI
    if args.gui or (not args.input_file and TKINTER_AVAILABLE):
        if not TKINTER_AVAILABLE:
            print("Tkinter não disponível. Use modo CLI.")
            return 1

        root = tk.Tk()
        app = WhisperGUI(root)
        root.mainloop()
        return 0

    # Modo CLI
    if not args.input_file:
        parser.print_help()
        return 1

    engine = TranscriptionEngine(
        model_size=args.model,
        use_gpu=not args.no_gpu,
        language=args.language,
        min_silence_duration=args.min_silence
    )

    try:
        result = engine.transcribe(
            args.input_file,
            args.output,
            generate_silences=not args.no_silences,
            include_words=not args.no_words
        )
        print("\n✅ Processo concluído com sucesso!")
        return 0
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(cli_mode())
