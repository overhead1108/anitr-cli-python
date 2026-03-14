import os
import sys
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.spinner import Spinner
from typing import List, Optional, Union
import click

console = Console()

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def show_error(message: str):
    console.print(Panel(f"❌ [bold red]Hata:[/bold red] {message}", border_style="red"))

class SelectionMenu:
    def __init__(self, items: List[str], label: str):
        self.items = items
        self.label = label
        self.selected_index = 0

    def display(self):
        clear_screen()
        console.print(f"[bold magenta]{self.label}[/bold magenta]")
        for i, item in enumerate(self.items):
            if i == self.selected_index:
                console.print(f"> [bold cyan]{item}[/bold cyan]")
            else:
                console.print(f"  {item}")

    def run(self) -> Optional[str]:
        # Basic interactive menu using click.getchar
        if not self.items:
            return None
            
        while True:
            self.display()
            key = click.getchar()
            
            if key == '\r': # Enter
                return self.items[self.selected_index]
            elif key == '\x1b': # ESC or ANSI Arrow
                # Some terminals send ANSI sequences even on Windows
                try:
                    key2 = click.getchar()
                    if key2 == '[':
                        key3 = click.getchar()
                        if key3 == 'A': # Up
                            self.selected_index = (self.selected_index - 1) % len(self.items)
                        elif key3 == 'B': # Down
                            self.selected_index = (self.selected_index + 1) % len(self.items)
                except:
                    return None # Actual ESC or error
            elif key in ('\xe0', '\x00'): # Windows Arrow Keys (msvcrt)
                try:
                    key2 = click.getchar()
                    if key2 == 'H': # Up
                        self.selected_index = (self.selected_index - 1) % len(self.items)
                    elif key2 == 'P': # Down
                        self.selected_index = (self.selected_index + 1) % len(self.items)
                except:
                    pass
            elif key in ('k', 'w'): # Up (Vim/WASD)
                self.selected_index = (self.selected_index - 1) % len(self.items)
            elif key in ('j', 's'): # Down (Vim/WASD)
                self.selected_index = (self.selected_index + 1) % len(self.items)
            elif key == 'q':
                sys.exit(0)

def selection_list(items: List[str], label: str) -> Optional[str]:
    menu = SelectionMenu(items, label)
    return menu.run()

def input_from_user(label: str) -> str:
    return click.prompt(label, type=str)

def multi_select_list(items: List[str], label: str) -> List[str]:
    # Simple implementation: ask for numbers or comma separated
    console.print(f"[bold magenta]{label}[/bold magenta]")
    for i, item in enumerate(items):
        console.print(f"{i+1}. {item}")
    
    selected_indices = click.prompt("Seçilenlerin numaralarını girin (ör: 1,2,5)", type=str)
    try:
        indices = [int(x.strip()) - 1 for x in selected_indices.split(",") if x.strip()]
        return [items[i] for i in indices if 0 <= i < len(items)]
    except:
        return []

class LoadingSpinner:
    def __init__(self, message: str):
        self.message = message
        self.spinner = Spinner("dots", text=message)
        
    def __enter__(self):
        # In a real app we'd use a thread or live display
        console.print(f"⌛ {self.message}...")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def update(self, message: str):
        self.message = message
        console.print(f"⌛ {message}...")
