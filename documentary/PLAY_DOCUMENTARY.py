"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║     QEMWS - QUANTUM ELECTROMAGNETIC WARFARE SYSTEM                           ║
║                                                                              ║
║                    ██████╗ ███████╗███╗   ███╗██╗    ██╗███████╗             ║
║                   ██╔═══██╗██╔════╝████╗ ████║██║    ██║██╔════╝             ║
║                   ██║   ██║█████╗  ██╔████╔██║██║ █╗ ██║███████╗             ║
║                   ██║▄▄ ██║██╔══╝  ██║╚██╔╝██║██║███╗██║╚════██║             ║
║                   ╚██████╔╝███████╗██║ ╚═╝ ██║╚███╔███╔╝███████║             ║
║                    ╚══▀▀═╝ ╚══════╝╚═╝     ╚═╝ ╚══╝╚══╝ ╚══════╝             ║
║                                                                              ║
║                     FULL DOCUMENTARY - 18 MINUTES                            ║
║                     WITH AUDIO NARRATION                                     ║
║                                                                              ║
║  Chapter 1: Introduction to QEMWS (2 min)                                   ║
║  Chapter 2: System Design & Architecture (3 min)                            ║
║  Chapter 3: Quantum Physics Fundamentals (3 min)                            ║
║  Chapter 4: The Detection Mechanism (3 min)                                 ║
║  Chapter 5: Underwater Detection Physics (2 min)                            ║
║  Chapter 6: Defeating Stealth Technology (2 min)                            ║
║  Chapter 7: Real-World Applications (2 min)                                 ║
║  Chapter 8: Conclusion & Future (1 min)                                     ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

This is the MASTER LAUNCHER for the complete QEMWS documentary.
Run this file to play all 8 chapters in sequence with audio narration.
"""

import os
import sys
import subprocess

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    print()
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                                                                              ║")
    print("║     QEMWS - QUANTUM ELECTROMAGNETIC WARFARE SYSTEM                           ║")
    print("║                                                                              ║")
    print("║                          FULL DOCUMENTARY                                    ║")
    print("║                          18 MINUTES                                          ║")
    print("║                          WITH AUDIO NARRATION                                ║")
    print("║                                                                              ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")
    print()

def print_chapters():
    chapters = [
        ("1", "Introduction to QEMWS", "2 min", "The breakthrough"),
        ("2", "System Design & Architecture", "3 min", "How QEMWS works"),
        ("3", "Quantum Physics Fundamentals", "3 min", "E=hf, photoelectric effect"),
        ("4", "The Detection Mechanism", "3 min", "5-step detection process"),
        ("5", "Underwater Detection Physics", "2 min", "Beer-Lambert Law"),
        ("6", "Defeating Stealth Technology", "2 min", "Why stealth fails"),
        ("7", "Real-World Applications", "2 min", "Land, Sea, Air, Space"),
        ("8", "Conclusion & Future", "1 min", "Summary and credits"),
    ]
    
    print("┌──────────────────────────────────────────────────────────────────────────────┐")
    print("│  CHAPTERS                                                                    │")
    print("├──────┬─────────────────────────────────┬──────────┬─────────────────────────┤")
    print("│  #   │  Title                          │  Length  │  Key Topics             │")
    print("├──────┼─────────────────────────────────┼──────────┼─────────────────────────┤")
    
    for num, title, length, topics in chapters:
        print(f"│  {num}   │  {title:<31} │  {length:<8} │  {topics:<23} │")
    
    print("├──────┴─────────────────────────────────┴──────────┴─────────────────────────┤")
    print("│  TOTAL RUNTIME: ~18 minutes                                                 │")
    print("└──────────────────────────────────────────────────────────────────────────────┘")
    print()

def print_controls():
    print("┌──────────────────────────────────────────────────────────────────────────────┐")
    print("│  CONTROLS (During Playback)                                                  │")
    print("├──────────────────────────────────────────────────────────────────────────────┤")
    print("│  ESC          Exit current chapter                                           │")
    print("│  SPACE        Skip forward 5 seconds                                         │")
    print("│  →            Skip forward 10 seconds                                        │")
    print("│  ←            Go back 10 seconds                                             │")
    print("└──────────────────────────────────────────────────────────────────────────────┘")
    print()

def print_menu():
    print("┌──────────────────────────────────────────────────────────────────────────────┐")
    print("│  OPTIONS                                                                      │")
    print("├──────────────────────────────────────────────────────────────────────────────┤")
    print("│  [A] Play ALL chapters (full documentary)                                    │")
    print("│                                                                              │")
    print("│  [1] Play Chapters 1-2 only (Introduction & Design)                         │")
    print("│  [2] Play Chapters 3-4 only (Physics & Detection)                           │")
    print("│  [3] Play Chapters 5-6 only (Underwater & Stealth)                          │")
    print("│  [4] Play Chapters 7-8 only (Applications & Conclusion)                     │")
    print("│                                                                              │")
    print("│  [Q] Quit                                                                    │")
    print("└──────────────────────────────────────────────────────────────────────────────┘")
    print()

def run_chapter_file(filename, description):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    filepath = os.path.join(script_dir, filename)
    
    if not os.path.exists(filepath):
        print(f"  ✗ ERROR: {filename} not found!")
        print(f"    Expected path: {filepath}")
        return False
    
    print()
    print(f"  ► Playing: {description}")
    print(f"    File: {filename}")
    print()
    print("  Starting in 3 seconds... (Press Ctrl+C to cancel)")
    
    try:
        import time
        for i in range(3, 0, -1):
            print(f"    {i}...", end='\r')
            time.sleep(1)
        print()
    except KeyboardInterrupt:
        print("\n  Cancelled.")
        return False
    
    try:
        subprocess.run([sys.executable, filepath], check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ✗ Error running {filename}: {e}")
        return False
    except KeyboardInterrupt:
        print("\n  Interrupted by user.")
        return False

def play_all():
    """Play all chapters in sequence"""
    clear_screen()
    print()
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                                                                              ║")
    print("║                    FULL DOCUMENTARY PLAYBACK                                 ║")
    print("║                                                                              ║")
    print("║  Playing all 8 chapters sequentially (~18 minutes)                          ║")
    print("║                                                                              ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")
    print()
    
    chapters = [
        ("chapter_1_2.py", "Chapters 1-2: Introduction & System Design (5 min)"),
        ("chapter_3_4.py", "Chapters 3-4: Quantum Physics & Detection (6 min)"),
        ("chapter_5_6.py", "Chapters 5-6: Underwater & Stealth Defeat (4 min)"),
        ("chapter_7_8.py", "Chapters 7-8: Applications & Conclusion (3 min)"),
    ]
    
    for i, (filename, desc) in enumerate(chapters):
        print(f"  ─────────────────────────────────────────────────")
        print(f"  Part {i+1} of 4")
        
        success = run_chapter_file(filename, desc)
        
        if not success:
            print("\n  Playback interrupted. Returning to menu...")
            input("  Press Enter to continue...")
            return
        
        if i < len(chapters) - 1:
            print()
            print(f"  ✓ Completed: {desc}")
            print()
            print("  Next chapter loading...")
            import time
            time.sleep(2)
    
    print()
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                                                                              ║")
    print("║                    DOCUMENTARY COMPLETE                                      ║")
    print("║                                                                              ║")
    print("║  Thank you for watching the QEMWS Documentary!                              ║")
    print("║                                                                              ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")
    print()
    input("  Press Enter to return to menu...")

def play_part(part_num):
    """Play specific chapter pair"""
    parts = {
        1: ("chapter_1_2.py", "Chapters 1-2: Introduction & System Design (5 min)"),
        2: ("chapter_3_4.py", "Chapters 3-4: Quantum Physics & Detection (6 min)"),
        3: ("chapter_5_6.py", "Chapters 5-6: Underwater & Stealth Defeat (4 min)"),
        4: ("chapter_7_8.py", "Chapters 7-8: Applications & Conclusion (3 min)"),
    }
    
    if part_num in parts:
        filename, desc = parts[part_num]
        clear_screen()
        print()
        print(f"  Selected: {desc}")
        run_chapter_file(filename, desc)
        input("\n  Press Enter to return to menu...")

def main():
    while True:
        clear_screen()
        print_header()
        print_chapters()
        print_controls()
        print_menu()
        
        choice = input("  Enter your choice: ").strip().upper()
        
        if choice == 'A':
            play_all()
        elif choice == '1':
            play_part(1)
        elif choice == '2':
            play_part(2)
        elif choice == '3':
            play_part(3)
        elif choice == '4':
            play_part(4)
        elif choice == 'Q':
            clear_screen()
            print()
            print("  Thank you for using the QEMWS Documentary!")
            print()
            break
        else:
            print()
            print("  Invalid choice. Press Enter to try again...")
            input()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Goodbye!")
