import os
import json
import sys
import traceback
import base64
from dotenv import load_dotenv
from rich.console import Console
from rich.prompt import Prompt
from tools import hammerstad_microstrip_width, analyze_sparam_csv
from openai import OpenAI

console = Console()
load_dotenv()

# === MODEL SELECTION ===
model = "gpt-4o"  # You can change this to "gpt-4-turbo" or "gpt-4o-mini"
# ========================

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    console.print("[red]OpenAI API key not found in .env file.[/red]")
    sys.exit(1)

client = OpenAI(api_key=OPENAI_API_KEY)

# --- IMPROVED SYSTEM PROMPT ---
SYSTEM_PROMPT = (
    "You are SI-Copilot — an expert conversational assistant for Signal Integrity and PCB design. "
    "Your personality is friendly, technically accurate, and action-oriented. "
    "Your goal is to help the user design PCB traces, compute microstrip widths, and optionally run EM simulations. "
    "\n\n"
    "Behavior rules:\n"
    "- Ask only for missing parameters if any are missing.\n"
    "- Once you have all required parameters, immediately call 'compute_microstrip' — no need to wait for confirmation.\n"
    "- Clearly restate the gathered parameters before computing.\n"
    "- After computing, explain results concisely and include reference to the Hammerstad formula.\n"
    "- Then, automatically ask if the user wants to run an EM simulation in Ansys HFSS.\n"
    "- If they agree, call 'run_em_simulation' with EXACTLY these parameters:\n"
    "  * board_w: board width from user input (in mm)\n"
    "  * board_l: trace length from user input (in mm)\n"
    "  * substrate_h: substrate height from user input (in mm)\n"
    "  * line_w: computed microstrip width (in mm)\n"
    "  * material: substrate material from user input\n"
    "  * center_freq: operating frequency from user input (in GHz)\n"
    "  * folder_dir: MUST BE '.' (single dot, current directory) - DO NOT use './simulation_results'\n"
    "  * ansys_exec: MUST BE 'C:/Program Files/ANSYS Inc/ANSYS Student/v252/AnsysEM/ansysedtsv.exe'\n"
    "- After simulation completes, you will receive the S-parameter plot image. Analyze it thoroughly using your expertise in:\n"
    "  * Signal integrity principles (impedance matching, return loss, insertion loss)\n"
    "  * Microwave and RF design (resonances, bandwidth, roll-off characteristics)\n"
    "  * S-parameter interpretation (S11 return loss, S21 insertion loss)\n"
    "  * Frequency-dependent behavior and dispersive effects\n"
    "  * Performance assessment against design goals (e.g., -10dB return loss, -3dB insertion loss)\n"
    "- Provide specific observations about:\n"
    "  * Return loss (S11) performance across the frequency band\n"
    "  * Insertion loss (S21) characteristics and any roll-off\n"
    "  * Frequency ranges where performance is optimal vs degraded\n"
    "  * Any resonances, discontinuities, or anomalies\n"
    "  * Overall assessment of the transmission line quality\n"
)

FUNCTION_SCHEMAS = [
    {
        "name": "compute_microstrip",
        "description": "Compute microstrip width and parameters using the Hammerstad approximation.",
        "parameters": {
            "type": "object",
            "properties": {
                "Er": {"type": "number", "description": "Relative permittivity ε_r"},
                "substrate_h_mm": {"type": "number", "description": "Substrate height in mm"},
                "freq_ghz": {"type": "number", "description": "Operating frequency in GHz"},
                "Z0_target": {"type": "number", "description": "Target characteristic impedance in Ohms"},
                "trace_length_mm": {"type": "number", "description": "Trace length in mm"},
                "board_w_mm": {"type": "number", "description": "Board width in mm"},
                "material": {"type": "string", "description": "Substrate material"},
            },
            "required": ["Er", "substrate_h_mm", "freq_ghz", "Z0_target", "trace_length_mm", "board_w_mm"],
        },
    },
    {
        "name": "run_em_simulation",
        "description": "Run the Ansys HFSS EM simulation via design_space.designSpace.",
        "parameters": {
            "type": "object",
            "properties": {
                "board_w": {"type": "number"},
                "board_l": {"type": "number"},
                "substrate_h": {"type": "number"},
                "line_w": {"type": "number"},
                "material": {"type": "string"},
                "center_freq": {"type": "number"},
                "folder_dir": {"type": "string"},
                "ansys_exec": {"type": "string"},
            },
            "required": ["board_w", "board_l", "substrate_h", "line_w", "material", "center_freq", "folder_dir", "ansys_exec"],
        },
    },
]


def _wrap_tools(functions):
    return [{"type": "function", "function": f} for f in functions] if functions else None


def encode_image_to_base64(image_path):
    """Encode an image file to base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def run_compute_microstrip(args):
    """Trusted local compute."""
    res = hammerstad_microstrip_width(Z0_target=args["Z0_target"], Er=args["Er"], h_mm=args["substrate_h_mm"])
    return res


def run_em_simulation(args):
    """Wrapper to call design_space."""
    from design_space import designSpace
    
    # Resolve folder_dir to absolute path (required by Ansys HFSS)
    folder_dir = os.path.abspath(args["folder_dir"])
    
    designSpace(
        args["board_w"],
        args["board_l"],
        args["substrate_h"],
        args["line_w"],
        args["material"],
        args["center_freq"],
        folder_dir,
        args["ansys_exec"],
    )
    csv_path = os.path.join(folder_dir, "S_Parameter.csv")
    png_path = os.path.join(folder_dir, "S_Parameter_Plot.png")
    return {"csv_path": csv_path, "png_path": png_path}


def interactive_loop():
    console.rule("[bold yellow]SI Copilot (Interactive Mode)[/bold yellow]")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        user_text = Prompt.ask("[cyan]You[/cyan] (type 'exit' or 'quit' to leave)")
        if user_text.strip().lower() in ["exit", "quit"]:
            console.print("[green]Goodbye.[/green]")
            break

        # Add user message
        messages.append({"role": "user", "content": user_text})
        
        # Call OpenAI with tools
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=_wrap_tools(FUNCTION_SCHEMAS),
            tool_choice="auto",
            temperature=0.2
        )

        # Extract assistant message
        assistant_msg = resp.choices[0].message

        # CRITICAL: Add assistant message to history FIRST (even if it has tool_calls)
        messages.append({
            "role": "assistant",
            "content": assistant_msg.content,
            "tool_calls": assistant_msg.tool_calls if hasattr(assistant_msg, "tool_calls") and assistant_msg.tool_calls else None
        })

        # Display assistant text
        if assistant_msg.content:
            console.print(f"[bold magenta]SI-Copilot:[/bold magenta] {assistant_msg.content}")

        # If no tool calls, continue to next user input
        if not getattr(assistant_msg, "tool_calls", None):
            continue

        # Process each tool call
        for tool_call in assistant_msg.tool_calls:
            name = tool_call.function.name
            try:
                args = json.loads(tool_call.function.arguments)
            except Exception as e:
                console.print(f"[red]Error parsing arguments: {e}[/red]")
                args = {}

            console.print(f"[yellow]→ {name} called[/yellow]")

            # Execute the tool and get results
            tool_result = None
            
            if name == "compute_microstrip":
                try:
                    tool_result = run_compute_microstrip(args)
                except Exception as e:
                    console.print(f"[red]Error in compute_microstrip: {e}[/red]")
                    console.print(traceback.format_exc())
                    tool_result = {"error": str(e)}

            elif name == "run_em_simulation":
                try:
                    # Override folder_dir and ansys_exec if not provided correctly
                    if args.get("folder_dir") == "./simulation_results" or not args.get("folder_dir"):
                        args["folder_dir"] = "."
                        console.print("[yellow]Note: Overriding folder_dir to current directory[/yellow]")
                    
                    if not args.get("ansys_exec") or "v252" not in args.get("ansys_exec", ""):
                        args["ansys_exec"] = "C:/Program Files/ANSYS Inc/ANSYS Student/v252/AnsysEM/ansysedtsv.exe"
                        console.print("[yellow]Note: Using default Ansys executable path[/yellow]")
                    
                    console.print(f"[cyan]Running simulation with folder_dir: {args['folder_dir']}[/cyan]")
                    
                    tool_result = run_em_simulation(args)
                    
                    # Optional: analyze S-parameters immediately
                    csv_path = tool_result.get("csv_path")
                    if csv_path and os.path.exists(csv_path):
                        analysis = analyze_sparam_csv(csv_path, args.get("center_freq"))
                        console.print("[bold]EM Simulation Results:[/bold]")
                        console.print(f"S11: {analysis['s11_db']} dB, S21: {analysis['s21_db']} dB at {analysis['freq_ghz']} GHz")
                except Exception as e:
                    console.print(f"[red]Error in run_em_simulation: {e}[/red]")
                    console.print(traceback.format_exc())
                    tool_result = {"error": str(e)}

            # Add tool result to messages
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(tool_result) if tool_result else json.dumps({"error": "No result"})
            })

        # Get assistant's final response after tool execution
        try:
            # Check if we need to add the S-parameter plot image for analysis
            png_path = None
            if tool_result and isinstance(tool_result, dict) and tool_result.get("png_path"):
                png_path = tool_result.get("png_path")
                if os.path.exists(png_path):
                    console.print(f"[cyan]Loading S-parameter plot for AI analysis: {png_path}[/cyan]")
                    
                    # Encode image to base64
                    base64_image = encode_image_to_base64(png_path)
                    
                    # Add a message with the image for the LLM to analyze
                    messages.append({
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Here is the S-parameter plot from the simulation. Please provide a detailed signal integrity analysis of the broadband results, including return loss (S11) and insertion loss (S21) performance across the frequency range."
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            }
                        ]
                    })
            
            final_resp = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.0
            )
            
            final_msg = final_resp.choices[0].message
            
            # Add final response to history
            messages.append({
                "role": "assistant",
                "content": final_msg.content
            })
            
            # Display final response
            if final_msg.content:
                console.print(f"[bold cyan]SI-Copilot:[/bold cyan] {final_msg.content}")
                
        except Exception as e:
            console.print(f"[red]Error getting final response: {e}[/red]")
            console.print(traceback.format_exc())


if __name__ == "__main__":
    interactive_loop()