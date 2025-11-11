# Signal Integrity Copilot (SI-Copilot)

**SI-Copilot** is an **LLM-assisted Signal Integrity (SI) design tool** that guides engineers through **microstrip line design, computation, and EM simulation**.  
It combines **AI reasoning (OpenAI GPT models)** with **analytical modeling (Hammerstad approximation)** and optional **full-wave EM analysis via Ansys HFSS**.

The project demonstrates how **LLM engineering, tool-calling, and simulation automation** can streamline PCB design workflows — turning conversational requests into computed, verifiable designs.

---

## Overview

Given a user’s conversational input such as:

> “Design a 50-ohm microstrip line on FR4 with 1.5 mm substrate height at 7 GHz.”

the assistant automatically:
1. Extracts parameters (substrate height, dielectric constant, impedance, frequency, etc.).
2. Computes the **microstrip width and effective permittivity** using the **Hammerstad and Jensen (1980)** model.
3. Optionally runs an **Ansys HFSS EM simulation** via `design_space.py`.
4. Generates **S-parameters**, plots, and a CSV summary.
5. Provides **textual explanations and verification guidance** — conversationally.

---

## Assumptions

- The user has **Ansys HFSS** installed and licensed (for EM simulation steps).  
- The **HFSS executable path** and **project folder** are valid and supplied in the system prompt to the LLM in the main file.
- The **LLM API keys** (OpenAI, Anthropic, etc.) are defined in `.env`.
- Python ≥ **3.10** and [`uv`](https://docs.astral.sh/uv/) are available.
- The **Hammerstad formula** is used for width computation, assuming quasi-TEM propagation.

---

## Project Structure

### **Main Files**
| File | Description |
|------|--------------|
| `README.md` | This file. |
| `design_space.py` | HFSS interface for EM simulation; generates `.s2p`, `.csv`, and `.png` results. |
| `main.py` | Core conversational assistant (CLI) that integrates LLM reasoning with computation and tool-calling. |
| `MicrostripLine_v2.aedt` | HFSS project template used for EM simulation setup. |
| `pyproject.toml` | Project metadata and dependency configuration for `uv` or `pip`. |
| `requirements.txt` | Plain dependency list (mirrors `pyproject.toml`). |
| `LICENSE` | Text saying exactly what you can and cannot do with this work. |

---

### **Output / Generated Files**
| File | Description |
|------|--------------|
| `uv.lock` | Auto-generated lock file tracking environment versions. |
| `MicrostripLine_v3.s2p` | HFSS-generated Touchstone S-parameter file for the microstrip. |
| `S_Parameter.csv` | Extracted numeric results containing frequency, S11, and S21 at the design frequency. |
| `S_Parameter_Plot.png` | Broadband S-parameter plot (magnitude vs frequency). |
| `temp.log` | Runtime logs and debug traces for the EM run. |
| `temp.py` | Temporary intermediate script used during EM run. |
| `tools.py` | Helper functions — Hammerstad computation and S-parameter CSV analysis utilities. |

---

## Flow Summary

### 0 Environment Setup
Clone the repository and set up the Python environment using **uv**:

```bash
uv sync
```

This installs:
```
openai, python-dotenv, rich, pandas, matplotlib, numpy, PyYAML, gradio
```

Create your `.env` file containing API keys for your Frontier LLMs of choice. 
Your `.env` file should contain at least:
```
OPENAI_API_KEY=sk-...
```

Then, edit the paths for the **HFSS executable** and **project folder** in the system prompt 
to the LLM in the main file.
---

### 1 Launch SI-Copilot (CLI Mode)

Run:
```bash
python main.py
```

You’ll see:
```
─────────────────────────────────────────────
SI Copilot (Interactive Mode)
─────────────────────────────────────────────
You (type 'exit' or 'quit' to leave):
```

Example session:
```
You: I want to design a 50-ohm microstrip on FR4 at 7GHz.
SI-Copilot: Great! Let's confirm your parameters...
→ compute_microstrip called
SI-Copilot: The computed trace width is 3.02 mm. Based on Hammerstad...
Would you like to run an EM simulation in HFSS?
```

---

### 2 EM Simulation (Optional)

If the user answers **yes**, the system calls:
```python
designSpace(board_w, board_l, substrate_h, line_w, material, center_freq, folder_dir, ansys_exec)
```
and produces:
- `MicrostripLine_v3.s2p`
- `S_Parameter.csv`
- `S_Parameter_Plot.png`

SI-Copilot then interprets:
- **S11** (reflection)
- **S21** (transmission)
- Bandwidth performance at the target frequency.

---

### 3 Visualization and Interpretation

After simulation:
- Results are plotted (`S_Parameter_Plot.png`).
- The CSV is parsed to extract the S11/S21 at design frequency.
- The assistant provides interpretation such as:
  > “At 7 GHz, S11 = −31.6 dB and S21 = −0.99 dB — indicating good matching and low loss.”

---

## How the Flow Works Internallyr

| Step | Component | Description |
|------|------------|--------------|
| 1 | `main.py` | Conversational orchestration using OpenAI tool-calling (`compute_microstrip`, `run_em_simulation`). |
| 2 | `tools.py` | Performs the Hammerstad calculation and optional CSV post-analysis. |
| 3 | `design_space.py` | Automates HFSS simulation using template `.aedt` files and exports results. |
| 4 | OpenAI LLM | Provides parameter parsing, dialogue handling, and descriptive analysis. |
| 5 | Rich console output | Color-coded messages for computation, progress, and results. |

---

## Hammerstad and Jensen Formula

The **Hammerstad and Jensen (1980)** model provides accurate closed-form equations for microstrip characteristic impedance and effective dielectric constant.

![Characteristic Impedance](figures/Z_0.png)  
*Characteristic Impedance* \( Z_0 = \frac{60}{\sqrt{\varepsilon_{eff}}} \ln \left( 8\frac{h}{W} + 0.25\frac{W}{h} \right) \)

where
![Effective Dielectric Constant](figures/e_eff.png)  
*Effective Dielectric Constant* \( \varepsilon_{eff} = \frac{\varepsilon_r + 1}{2} + \frac{\varepsilon_r - 1}{2} \left( \frac{1}{\sqrt{1 + 12h/W}} \right) \)

### Citation
Hammerstad, E. O., & Jensen, Ø. (1980). *Accurate Models for Microstrip Computer-Aided Design*. IEEE MTT-S International Microwave Symposium Digest, 407–409. DOI: [10.1109/MWSYM.1980.1124303](https://doi.org/10.1109/MWSYM.1980.1124303)

---

## Example Output Summary

| Parameter | Value |
|------------|--------|
| ε_r | 4.4 |
| h | 1.5 mm |
| Z₀ | 50 Ω |
| f | 7 GHz |
| Computed width | 3.02 mm |
| S11 (7 GHz) | −31.6 dB |
| S21 (7 GHz) | −0.99 dB |

---

## Troubleshooting

| Issue | Likely Cause | Fix |
|-------|---------------|-----|
| `tool_choice` or `tool` message errors | OpenAI SDK mismatch | Ensure `openai>=1.0.0` and use this repo’s `main.py`. |
| HFSS simulation doesn’t start | Invalid `ansys_exec` path | Pass the correct HFSS executable location. |
| No `.csv` or `.png` output | Simulation failure | Check `temp.log` for errors from `design_space.py`. |

---

## Disclaimer
This repository does **not** include any Ansys binaries or solver software.
It is your responsibility to comply with the Ansys Student License Agreement
when using the `.aedt` files.