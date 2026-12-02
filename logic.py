<<<<<<< HEAD
import copy
import glob
import os
import random
from datetime import datetime
from typing import Dict, List, Optional, Tuple

Coord = Tuple[int, int]
Move = Tuple[Coord, Coord]


class BasePegSolitaire:
    """Core game logic and recording/replay support for Peg Solitaire."""

    INVALID = -1
    EMPTY = 0
    PEG = 1

    def __init__(self, size: int = 7, board_type: str = "English", record_enabled: bool = True):
        if size not in (7, 9):
            raise ValueError("Board size must be 7 or 9.")
        if board_type not in ("English", "European"):
            raise ValueError("Board type must be 'English' or 'European'.")

        self.size = size
        self.board_type = board_type
        self.record_enabled = record_enabled
        self.mode = "Base"
        self.board: List[List[int]] = []
        self.initial_board: List[List[int]] = []
        self.move_history: List[str] = []
        self.recorded_events: List[dict] = []
        self.move_count: int = 0
        self._initialize_board()

    def _is_valid_cell(self, r: int, c: int) -> bool:
        """Determines whether (r, c) is part of the playable board geometry."""
        if not (0 <= r < self.size and 0 <= c < self.size):
            return False

        corner_cut = 2 if self.size == 7 else 3
        in_top = r < corner_cut
        in_bottom = r >= self.size - corner_cut
        in_left = c < corner_cut
        in_right = c >= self.size - corner_cut

        if not ((in_top or in_bottom) and (in_left or in_right)):
            return True

        if self.board_type == "English":
            return False

        # European diamond: keep the single corner cell closest to the center
        center = self.size // 2
        if in_top and in_left:
            return r == corner_cut - 1 and c == corner_cut - 1
        if in_top and in_right:
            return r == corner_cut - 1 and c == self.size - corner_cut
        if in_bottom and in_left:
            return r == self.size - corner_cut and c == corner_cut - 1
        if in_bottom and in_right:
            return r == self.size - corner_cut and c == self.size - corner_cut

        return False

    def _initialize_board(self) -> None:
        """Creates the initial board with pegs on all valid cells except the center hole."""
        center = self.size // 2
        self.board = []
        for r in range(self.size):
            row = []
            for c in range(self.size):
                if not self._is_valid_cell(r, c):
                    row.append(self.INVALID)
                elif r == center and c == center:
                    row.append(self.EMPTY)
                else:
                    row.append(self.PEG)
            self.board.append(row)

        self.initial_board = copy.deepcopy(self.board)
        self.move_history = []
        self.recorded_events = []
        self.move_count = 0

    def _to_algebraic(self, r: int, c: int) -> str:
        """Converts 0-based (row, col) to algebraic notation like 'd4'."""
        col_letter = chr(ord("a") + c)
        row_number = self.size - r
        return f"{col_letter}{row_number}"

    def is_valid_move(self, start: Coord, end: Coord) -> bool:
        """Checks if jumping from start to end over an adjacent peg into an empty cell is legal."""
        sr, sc = start
        er, ec = end

        if not (0 <= sr < self.size and 0 <= sc < self.size):
            return False
        if not (0 <= er < self.size and 0 <= ec < self.size):
            return False

        if self.board[sr][sc] != self.PEG:
            return False
        if self.board[er][ec] != self.EMPTY:
            return False

        dr = er - sr
        dc = ec - sc
        if not ((abs(dr) == 2 and dc == 0) or (dr == 0 and abs(dc) == 2)):
            return False

        mr, mc = (sr + er) // 2, (sc + ec) // 2
        return self.board[mr][mc] == self.PEG

    def make_move(self, start: Coord, end: Coord) -> bool:
        """Executes a valid jump move, removes the jumped peg, and records the move."""
        if not self.is_valid_move(start, end):
            return False

        sr, sc = start
        er, ec = end
        mr, mc = (sr + er) // 2, (sc + ec) // 2

        self.board[sr][sc] = self.EMPTY
        self.board[mr][mc] = self.EMPTY
        self.board[er][ec] = self.PEG
        self.move_count += 1

        notation = (
            f"{self.move_count}. "
            f"{self._to_algebraic(sr, sc)}x{self._to_algebraic(mr, mc)}->{self._to_algebraic(er, ec)} "
            f"| ({sr},{sc})->({er},{ec})"
        )
        self.move_history.append(notation)
        if self.record_enabled:
            self.recorded_events.append({
                "type": "MOVE",
                "start": [sr, sc],
                "end": [er, ec],
                "notation": notation,
            })
        return True

    def get_all_valid_moves(self) -> List[Move]:
        """Returns all legal (start, end) jump moves on the current board."""
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        moves: List[Move] = []
        for r in range(self.size):
            for c in range(self.size):
                if self.board[r][c] == self.PEG:
                    for dr, dc in directions:
                        target = (r + dr, c + dc)
                        if self.is_valid_move((r, c), target):
                            moves.append(((r, c), target))
        return moves

    def has_valid_moves(self) -> bool:
        """Returns True if at least one valid move exists."""
        return len(self.get_all_valid_moves()) > 0

    def is_game_over(self) -> bool:
        """Game ends when no valid moves remain."""
        return not self.has_valid_moves()

    def count_pegs(self) -> int:
        """Returns total number of pegs remaining on the board."""
        return sum(1 for row in self.board for cell in row if cell == self.PEG)

    def calculate_score(self) -> Tuple[int, bool]:
        """
        Center peg is worth 0 points; every other peg is worth -1 point.
        Player wins if score == 0 (only a single peg in the center).
        """
        center = self.size // 2
        score = 0
        for r in range(self.size):
            for c in range(self.size):
                if self.board[r][c] == self.PEG and not (r == center and c == center):
                    score -= 1
        won = score == 0 and self.count_pegs() == 1
        return score, won

    def save_game_log(self, log_dir: str = "game_logs", max_logs: int = 10) -> Optional[str]:
        """Saves the recorded game to a text file and keeps at most max_logs files."""
        if not self.record_enabled:
            return None

        os.makedirs(log_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filepath = os.path.join(log_dir, f"game_log_{timestamp}.txt")
        score, won = self.calculate_score()

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"Version: 2\n")
            f.write(f"Mode: {self.mode}\n")
            f.write(f"Board Size: {self.size}\n")
            f.write(f"Board Type: {self.board_type}\n")
            f.write(f"Final Score: {score}\n")
            f.write(f"Won: {won}\n")
            f.write(f"Total Moves: {self.move_count}\n")
            f.write("Initial Board:\n")
            for row in self.initial_board:
                f.write(" ".join(str(x) for x in row) + "\n")
            f.write("Events:\n")
            for event in self.recorded_events:
                if event["type"] == "MOVE":
                    sr, sc = event["start"]
                    er, ec = event["end"]
                    f.write(f"MOVE|{sr},{sc}|{er},{ec}|{event['notation']}\n")
                elif event["type"] == "RANDOMIZE":
                    flat_board = ",".join(str(x) for row in event["board"] for x in row)
                    f.write(f"RANDOMIZE|{flat_board}\n")

        self._prune_old_logs(log_dir, max_logs)
        return filepath

    @staticmethod
    def _prune_old_logs(log_dir: str, max_logs: int) -> None:
        """Deletes oldest log files when total stored logs exceed max_logs."""
        log_files = sorted(glob.glob(os.path.join(log_dir, "game_log_*.txt")))
        while len(log_files) > max_logs:
            oldest = log_files.pop(0)
            try:
                os.remove(oldest)
            except OSError:
                pass

    @staticmethod
    def load_game_log(filepath: str) -> dict:
        """Parses a saved game log text file into structured replay data."""
        meta: Dict[str, str] = {}
        initial_board: List[List[int]] = []
        events: List[dict] = []
        section: Optional[str] = None

        with open(filepath, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                if line == "Initial Board:":
                    section = "initial_board"
                    continue
                if line in ("Events:", "Moves:"):
                    section = "events"
                    continue

                if section is None and ":" in line:
                    key, val = line.split(":", 1)
                    meta[key.strip()] = val.strip()
                elif section == "initial_board":
                    initial_board.append([int(x) for x in line.split()])
                elif section == "events":
                    if line.startswith("MOVE|"):
                        parts = line.split("|", 3)
                        sr, sc = [int(v) for v in parts[1].split(",")]
                        er, ec = [int(v) for v in parts[2].split(",")]
                        notation = parts[3] if len(parts) > 3 else f"({sr},{sc})->({er},{ec})"
                        events.append({"type": "MOVE", "start": (sr, sc), "end": (er, ec), "notation": notation})
                    elif line.startswith("RANDOMIZE|"):
                        _, flat_str = line.split("|", 1)
                        vals = [int(v) for v in flat_str.split(",")]
                        size = int(meta.get("Board Size", len(initial_board) or 7))
                        grid = [vals[i * size:(i + 1) * size] for i in range(size)]
                        events.append({"type": "RANDOMIZE", "board": grid, "notation": "--- BOARD RANDOMIZED ---"})
                    else:
                        # Legacy Sprint 3 plain move line support
                        coords_part = line.split("|")[-1].strip()
                        left, right = coords_part.split("->")
                        sr, sc = [int(x.strip()) for x in left.strip("() ").split(",")]
                        er, ec = [int(x.strip()) for x in right.strip("() ").split(",")]
                        events.append({"type": "MOVE", "start": (sr, sc), "end": (er, ec), "notation": line})

        size = int(meta.get("Board Size", len(initial_board) or 7))
        board_type = meta.get("Board Type", "English")
        mode = meta.get("Mode", "Manual")
        return {
            "size": size,
            "board_type": board_type,
            "mode": mode,
            "initial_board": initial_board,
            "events": events,
        }


class ManualPegSolitaire(BasePegSolitaire):
    """Manual player game mode with board state randomization support."""

    def __init__(self, size: int = 7, board_type: str = "English", record_enabled: bool = True):
        super().__init__(size=size, board_type=board_type, record_enabled=record_enabled)
        self.mode = "Manual"

    def randomize_board(self, max_attempts: int = 50) -> None:
        """Randomizes remaining peg positions while preserving total peg count."""
        peg_count = self.count_pegs()
        valid_cells: List[Coord] = [
            (r, c)
            for r in range(self.size)
            for c in range(self.size)
            if self.board[r][c] != self.INVALID
        ]

        if peg_count <= 0 or peg_count >= len(valid_cells):
            return

        best_board = copy.deepcopy(self.board)
        for _ in range(max_attempts):
            candidate = [[self.INVALID if self.board[r][c] == self.INVALID else self.EMPTY for c in range(self.size)] for r in range(self.size)]
            chosen_pegs = set(random.sample(valid_cells, peg_count))
            for r, c in chosen_pegs:
                candidate[r][c] = self.PEG

            self.board = candidate
            best_board = copy.deepcopy(candidate)
            if self.has_valid_moves():
                break

        self.board = best_board
        self.move_history.append("--- BOARD RANDOMIZED ---")
        if self.record_enabled:
            self.recorded_events.append({
                "type": "RANDOMIZE",
                "board": copy.deepcopy(self.board),
                "notation": "--- BOARD RANDOMIZED ---",
            })


class AutomatedPegSolitaire(BasePegSolitaire):
    """Automated solver mode using center-proximity and mobility heuristics."""

    def __init__(self, size: int = 7, board_type: str = "English", record_enabled: bool = True):
        super().__init__(size=size, board_type=board_type, record_enabled=record_enabled)
        self.mode = "Automated"

    def _heuristic_score(self, move: Move) -> float:
        """Scores a candidate move based on proximity to center and remaining mobility."""
        (sr, sc), (er, ec) = move
        center = self.size / 2.0

        dist_before = abs(sr - center) + abs(sc - center)
        dist_after = abs(er - center) + abs(ec - center)
        center_pull = (dist_before - dist_after) * 2.0

        snapshot = copy.deepcopy(self.board)
        mr, mc = (sr + er) // 2, (sc + ec) // 2
        self.board[sr][sc] = self.EMPTY
        self.board[mr][mc] = self.EMPTY
        self.board[er][ec] = self.PEG
        mobility = len(self.get_all_valid_moves()) * 0.5
        self.board = snapshot

        return center_pull + mobility

    def get_next_automated_move(self) -> Optional[Move]:
        """Selects the highest-scoring legal move or None if no moves exist."""
        moves = self.get_all_valid_moves()
        if not moves:
            return None
        return max(moves, key=self._heuristic_score)

    def step_auto_move(self) -> bool:
        """Executes one automated move. Returns True if a move was made."""
        next_move = self.get_next_automated_move()
        if next_move is None:
            return False
        return self.make_move(next_move[0], next_move[1])
=======
from typing import List, Tuple, Set, Optional

class BoardType:
    ENGLISH = "English"
    EUROPEAN = "European"

class PegSolitaireLogic:
    """
    Handles all underlying board mechanics, validation, move execution,
    and game status checks for Peg Solitaire.
    """
    
    def __init__(self, size: int = 7, board_type: str = BoardType.ENGLISH):
        if size not in (7, 9):
            raise ValueError("Board size must be 7 or 9.")
        if board_type not in (BoardType.ENGLISH, BoardType.EUROPEAN):
            raise ValueError("Board type must be English or European.")
            
        self.size = size
        self.board_type = board_type
        self.center = (size // 2, size // 2)
        
        # Grid representation:
        # -1 = Out of bounds (invalid square)
        #  0 = Empty hole
        #  1 = Peg present
        self.grid: List[List[int]] = []
        self.reset_board()

    def _is_valid_coordinate(self, r: int, c: int) -> bool:
        """Determines if (r, c) is a playable hole on the selected board shape."""
        corner_size = 2 if self.size == 7 else 3
        
        # Check four corner cutouts
        top_left = (r < corner_size and c < corner_size)
        top_right = (r < corner_size and c >= self.size - corner_size)
        bottom_left = (r >= self.size - corner_size and c < corner_size)
        bottom_right = (r >= self.size - corner_size and c >= self.size - corner_size)
        
        if self.board_type == BoardType.ENGLISH:
            # English board removes the entire square corners
            return not (top_left or top_right or bottom_left or bottom_right)
            
        elif self.board_type == BoardType.EUROPEAN:
            # European board adds back the single inner square in each corner area
            if top_left:
                return (r == corner_size - 1 and c == corner_size - 1)
            if top_right:
                return (r == corner_size - 1 and c == self.size - corner_size)
            if bottom_left:
                return (r == self.size - corner_size and c == corner_size - 1)
            if bottom_right:
                return (r == self.size - corner_size and c == self.size - corner_size)
            return True
            
        return False

    def reset_board(self) -> None:
        """Initializes the board filled with pegs, leaving only the center hole empty."""
        self.grid = []
        for r in range(self.size):
            row = []
            for c in range(self.size):
                if self._is_valid_coordinate(r, c):
                    if (r, c) == self.center:
                        row.append(0)  # Center starts empty
                    else:
                        row.append(1)  # Filled with peg
                else:
                    row.append(-1)  # Invalid space
            self.grid.append(row)

    def get_valid_moves(self, start_pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Returns a list of destination (r, c) positions for valid jump moves from start_pos."""
        r, c = start_pos
        if not (0 <= r < self.size and 0 <= c < self.size):
            return []
        if self.grid[r][c] != 1:
            return []  # Must select a peg
            
        valid_destinations = []
        # Check 4 orthogonal directions: (dr, dc)
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        
        for dr, dc in directions:
            target_r, target_c = r + dr, c + dc
            mid_r, mid_c = r + dr // 2, c + dc // 2
            
            # Target square must be valid on grid and currently empty
            if (0 <= target_r < self.size and 0 <= target_c < self.size and
                    self.grid[target_r][target_c] == 0):
                # Middle square must contain a peg to jump over
                if self.grid[mid_r][mid_c] == 1:
                    valid_destinations.append((target_r, target_c))
                    
        return valid_destinations

    def make_move(self, start_pos: Tuple[int, int], end_pos: Tuple[int, int]) -> bool:
        """
        Attempts to make a move from start_pos to end_pos.
        Returns True if successful, False otherwise.
        """
        valid_dests = self.get_valid_moves(start_pos)
        if end_pos not in valid_dests:
            return False
            
        sr, sc = start_pos
        er, ec = end_pos
        mr, mc = (sr + er) // 2, (sc + ec) // 2
        
        # Execute jump: remove peg from start, remove skipped peg, place peg at end
        self.grid[sr][sc] = 0
        self.grid[mr][mc] = 0
        self.grid[er][ec] = 1
        
        return True

    def has_any_valid_moves(self) -> bool:
        """Checks if any peg on the board has a valid jump remaining."""
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == 1:
                    if len(self.get_valid_moves((r, c))) > 0:
                        return True
        return False

    def calculate_score(self) -> Tuple[int, int, bool]:
        """
        Calculates game score based on rules:
        - Peg in center: 0 points
        - Every other peg: -1 point
        - Win condition: 0 points (1 peg in center)
        Returns: (score, total_pegs_left, won_flag)
        """
        total_pegs = 0
        center_r, center_c = self.center
        center_has_peg = (self.grid[center_r][center_c] == 1)
        
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == 1:
                    total_pegs += 1
                    
        if center_has_peg:
            score = -(total_pegs - 1)
        else:
            score = -total_pegs
            
        won = (total_pegs == 1 and center_has_peg)
        return score, total_pegs, won
>>>>>>> ab88ea8a43291343d7da347c2625f3fb9310e983
