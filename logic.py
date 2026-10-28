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