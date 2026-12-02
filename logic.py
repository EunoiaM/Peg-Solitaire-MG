import os
import glob
import random
from datetime import datetime
from typing import List, Tuple, Optional


class BoardType:
    ENGLISH = "English"
    EUROPEAN = "European"


class GameMode:
    MANUAL = "Manual"
    AUTOMATED = "Automated"


class BasePegSolitaire:
    """
    Base class encapsulating shared Peg Solitaire rules, board geometry,
    move validation, scoring, and chess-style move recording.
    """

    def __init__(self, size: int = 7, board_type: str = BoardType.ENGLISH):
        if size not in (7, 9):
            raise ValueError("Board size must be 7 or 9.")
        if board_type not in (BoardType.ENGLISH, BoardType.EUROPEAN):
            raise ValueError("Board type must be English or European.")

        self.size = size
        self.board_type = board_type
        self.mode = GameMode.MANUAL
        self.center = (size // 2, size // 2)

        # Grid representation: -1 = Out of bounds, 0 = Empty hole, 1 = Peg present
        self.grid: List[List[int]] = []
        self.move_history: List[str] = []
        self.initial_grid_snapshot: List[List[int]] = []
        self.reset_board()

    def _is_valid_coordinate(self, r: int, c: int) -> bool:
        """Determines if (r, c) is a playable hole on the selected board shape."""
        corner_size = 2 if self.size == 7 else 3

        top_left = (r < corner_size and c < corner_size)
        top_right = (r < corner_size and c >= self.size - corner_size)
        bottom_left = (r >= self.size - corner_size and c < corner_size)
        bottom_right = (r >= self.size - corner_size and c >= self.size - corner_size)

        if self.board_type == BoardType.ENGLISH:
            return not (top_left or top_right or bottom_left or bottom_right)

        elif self.board_type == BoardType.EUROPEAN:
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
                    row.append(0 if (r, c) == self.center else 1)
                else:
                    row.append(-1)
            self.grid.append(row)

        self.move_history.clear()
        self.initial_grid_snapshot = [row[:] for row in self.grid]

    def _pos_to_chess_notation(self, pos: Tuple[int, int]) -> str:
        """Converts (row, col) into chess-like algebraic notation (e.g., (3, 3) -> d4)."""
        r, c = pos
        col_letter = chr(ord('a') + c)
        row_number = self.size - r
        return f"{col_letter}{row_number}"

    def _chess_notation_to_pos(self, notation: str) -> Tuple[int, int]:
        """Converts chess-like notation (e.g., 'd4') back into (row, col)."""
        col_letter = notation[0].lower()
        row_number = int(notation[1:])
        c = ord(col_letter) - ord('a')
        r = self.size - row_number
        return (r, c)

    def get_valid_moves(self, start_pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Returns a list of destination (r, c) positions for valid jump moves from start_pos."""
        r, c = start_pos
        if not (0 <= r < self.size and 0 <= c < self.size):
            return []
        if self.grid[r][c] != 1:
            return []

        valid_destinations = []
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]

        for dr, dc in directions:
            target_r, target_c = r + dr, c + dc
            mid_r, mid_c = r + dr // 2, c + dc // 2

            if (0 <= target_r < self.size and 0 <= target_c < self.size and
                    self.grid[target_r][target_c] == 0):
                if self.grid[mid_r][mid_c] == 1:
                    valid_destinations.append((target_r, target_c))

        return valid_destinations

    def get_all_valid_moves(self) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Returns all valid (start_pos, end_pos) jump pairs currently available on the board."""
        all_moves = []
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == 1:
                    for dest in self.get_valid_moves((r, c)):
                        all_moves.append(((r, c), dest))
        return all_moves

    def make_move(self, start_pos: Tuple[int, int], end_pos: Tuple[int, int]) -> bool:
        """Executes a jump move and logs it in chess-style notation."""
        valid_dests = self.get_valid_moves(start_pos)
        if end_pos not in valid_dests:
            return False

        sr, sc = start_pos
        er, ec = end_pos
        mr, mc = (sr + er) // 2, (sc + ec) // 2

        self.grid[sr][sc] = 0
        self.grid[mr][mc] = 0
        self.grid[er][ec] = 1

        move_num = len(self.move_history) + 1
        start_alg = self._pos_to_chess_notation(start_pos)
        mid_alg = self._pos_to_chess_notation((mr, mc))
        end_alg = self._pos_to_chess_notation(end_pos)
        self.move_history.append(f"{move_num}. {start_alg}x{mid_alg}->{end_alg} | ({sr},{sc})->({er},{ec})")

        return True

    def has_any_valid_moves(self) -> bool:
        """Checks if any peg on the board has a valid jump remaining."""
        return len(self.get_all_valid_moves()) > 0

    def calculate_score(self) -> Tuple[int, int, bool]:
        """
        Calculates game score:
        - Peg in center: 0 points
        - Every other peg: -1 point
        - Win condition: 0 points (1 peg in center)
        """
        total_pegs = 0
        center_r, center_c = self.center
        center_has_peg = (self.grid[center_r][center_c] == 1)

        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == 1:
                    total_pegs += 1

        score = -(total_pegs - 1) if center_has_peg else -total_pegs
        won = (total_pegs == 1 and center_has_peg)
        return score, total_pegs, won

    def save_game_log(self, log_dir: str = "game_logs", max_logs: int = 10) -> str:
        """
        Saves the completed/current game log to a text file and enforces
        a maximum cap of `max_logs` recorded files (rolling oldest out).
        """
        os.makedirs(log_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = os.path.join(log_dir, f"game_log_{timestamp}.txt")

        score, pegs_left, won = self.calculate_score()

        with open(filename, "w", encoding="utf-8") as f:
            f.write("=== PEG SOLITAIRE GAME LOG ===\n")
            f.write(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Board Size: {self.size}\n")
            f.write(f"Board Type: {self.board_type}\n")
            f.write(f"Game Mode: {self.mode}\n")
            f.write("INITIAL_GRID:\n")
            for row in self.initial_grid_snapshot:
                f.write(",".join(map(str, row)) + "\n")
            f.write("MOVES:\n")
            for entry in self.move_history:
                f.write(entry + "\n")
            f.write("RESULT:\n")
            f.write(f"Pegs Remaining: {pegs_left}\n")
            f.write(f"Final Score: {score}\n")
            f.write(f"Outcome: {'WIN' if won else 'GAME OVER'}\n")

        # Enforce rolling limit of up to `max_logs` recorded games
        existing_logs = sorted(glob.glob(os.path.join(log_dir, "game_log_*.txt")))
        while len(existing_logs) > max_logs:
            oldest = existing_logs.pop(0)
            try:
                os.remove(oldest)
            except OSError:
                pass

        return filename

    @staticmethod
    def parse_game_log(filepath: str) -> dict:
        """Parses a saved game log file so it can be replayed on the UI."""
        meta = {"size": 7, "board_type": BoardType.ENGLISH, "mode": GameMode.MANUAL, "initial_grid": [], "moves": []}
        section = None
        with open(filepath, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                if line.startswith("Board Size:"):
                    meta["size"] = int(line.split(":", 1)[1].strip())
                elif line.startswith("Board Type:"):
                    meta["board_type"] = line.split(":", 1)[1].strip()
                elif line.startswith("Game Mode:"):
                    meta["mode"] = line.split(":", 1)[1].strip()
                elif line == "INITIAL_GRID:":
                    section = "GRID"
                elif line == "MOVES:":
                    section = "MOVES"
                elif line == "RESULT:":
                    section = "RESULT"
                elif section == "GRID":
                    meta["initial_grid"].append([int(x) for x in line.split(",")])
                elif section == "MOVES":
                    # Format: "1. d2xd3->d4 | (5,3)->(3,3)"
                    coords_part = line.split("|")[1].strip()
                    start_str, end_str = coords_part.split("->")
                    sr, sc = map(int, start_str.strip("()").split(","))
                    er, ec = map(int, end_str.strip("()").split(","))
                    meta["moves"].append(((sr, sc), (er, ec), line))
        return meta


class ManualPegSolitaire(BasePegSolitaire):
    """
    Subclass representing a Manual Peg Solitaire session.
    Supports interactive human moves and mid-game board randomization.
    """

    def __init__(self, size: int = 7, board_type: str = BoardType.ENGLISH):
        super().__init__(size=size, board_type=board_type)
        self.mode = GameMode.MANUAL

    def randomize_board(self) -> None:
        """
        Randomizes the playable cells on the board while preserving peg count
        and ensuring at least one valid move exists if possible.
        """
        playable_coords = [
            (r, c) for r in range(self.size) for c in range(self.size) if self.grid[r][c] != -1
        ]
        peg_count = sum(1 for r, c in playable_coords if self.grid[r][c] == 1)

        # Keep at least 1 empty hole and at least 2 pegs if available
        peg_count = max(1, min(peg_count, len(playable_coords) - 1))

        for _ in range(25):
            chosen_pegs = set(random.sample(playable_coords, peg_count))
            for r, c in playable_coords:
                self.grid[r][c] = 1 if (r, c) in chosen_pegs else 0
            if self.has_any_valid_moves():
                break

        # Update snapshot and reset history since board was randomized
        self.move_history.clear()
        self.initial_grid_snapshot = [row[:] for row in self.grid]


class AutomatedPegSolitaire(BasePegSolitaire):
    """
    Subclass representing an Automated Peg Solitaire session.
    Uses a heuristic evaluation function to select and execute moves automatically.
    """

    def __init__(self, size: int = 7, board_type: str = BoardType.ENGLISH):
        super().__init__(size=size, board_type=board_type)
        self.mode = GameMode.AUTOMATED

    def choose_next_move(self) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """
        Evaluates all valid jumps and picks the best move using a center-gravity
        and mobility heuristic (prefers jumping pegs closer to the center and
        maintaining future jump options).
        """
        valid_moves = self.get_all_valid_moves()
        if not valid_moves:
            return None

        center_r, center_c = self.center
        scored_moves = []

        for start_pos, end_pos in valid_moves:
            sr, sc = start_pos
            er, ec = end_pos
            mr, mc = (sr + er) // 2, (sc + ec) // 2

            # Distance improvement toward center
            start_dist = abs(sr - center_r) + abs(sc - center_c)
            end_dist = abs(er - center_r) + abs(ec - center_c)
            center_gain = start_dist - end_dist

            # Simulate move to count resulting mobility (available follow-up moves)
            self.grid[sr][sc] = 0
            self.grid[mr][mc] = 0
            self.grid[er][ec] = 1
            future_mobility = len(self.get_all_valid_moves())
            # Undo simulation
            self.grid[sr][sc] = 1
            self.grid[mr][mc] = 1
            self.grid[er][ec] = 0

            # Avoid leaving isolated corners stranded when possible
            corner_bonus = 1.5 if (sr in (0, self.size - 1) or sc in (0, self.size - 1)) else 0.0
            score = (future_mobility * 1.2) + (center_gain * 1.5) + corner_bonus + random.uniform(0, 0.4)
            scored_moves.append((score, (start_pos, end_pos)))

        scored_moves.sort(key=lambda item: item[0], reverse=True)
        return scored_moves[0][1]

    def step_automated_move(self) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Chooses and executes a single automated move. Returns the move made, or None."""
        move = self.choose_next_move()
        if move is None:
            return None
        start_pos, end_pos = move
        if self.make_move(start_pos, end_pos):
            return move
        return None


# Backwards-compatible alias for Sprint 2 unit tests
PegSolitaireLogic = ManualPegSolitaire