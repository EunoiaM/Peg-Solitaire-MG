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