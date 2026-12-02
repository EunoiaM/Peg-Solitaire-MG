<<<<<<< HEAD
import unittest
from logic import PegSolitaireLogic, BoardType

class TestPegSolitaireLogic(unittest.TestCase):
    """
    Unit test suite for PegSolitaireLogic class.
    Tests core requirements outlined in Sprint 2:
    - User Story 1: Choose board size and type
    - User Story 2: Start a new game with chosen size/type
    - User Story 3: Making a valid or invalid move
    - User Story 4: Checking game over status and score calculation
    """

    # -------------------------------------------------------------
    # User Story 1 & 2: Board Selection & Initialization Tests
    # -------------------------------------------------------------
    def test_english_7x7_board_initialization(self):
        """Test English 7x7 board layout: corner bounds, initial peg count, and center hole."""
        print("\n--- Running Test: English 7x7 Board Initialization ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # English 7x7 removes 2x2 corners -> 33 playable cells total
        playable_cells = [(r, c) for r in range(7) for c in range(7) if game.grid[r][c] != -1]
        print(f"[INFO] Playable cells count: {len(playable_cells)} (Expected: 33)")
        self.assertEqual(len(playable_cells), 33)
        
        # Center cell (3,3) must be empty (0)
        print(f"[INFO] Center cell (3, 3) state: {game.grid[3][3]} (Expected: 0)")
        self.assertEqual(game.grid[3][3], 0)
        
        # Total starting pegs should be 32
        _, total_pegs, _ = game.calculate_score()
        print(f"[INFO] Starting peg count: {total_pegs} (Expected: 32)")
        self.assertEqual(total_pegs, 32)
        print("[SUCCESS] English 7x7 initialization passed.")

    def test_european_7x7_board_initialization(self):
        """Test European 7x7 board layout includes inner corner holes."""
        print("\n--- Running Test: European 7x7 Board Initialization ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.EUROPEAN)
        
        # European 7x7 adds back 4 inner corner positions -> 37 playable cells total
        playable_cells = [(r, c) for r in range(7) for c in range(7) if game.grid[r][c] != -1]
        print(f"[INFO] Playable cells count: {len(playable_cells)} (Expected: 37)")
        self.assertEqual(len(playable_cells), 37)
        
        # Verify specific European inner corner cell is valid and filled with a peg
        print(f"[INFO] European inner corner cell (1, 1) state: {game.grid[1][1]} (Expected: 1)")
        self.assertEqual(game.grid[1][1], 1)
        self.assertEqual(game.grid[3][3], 0)
        print("[SUCCESS] European 7x7 initialization passed.")

    def test_invalid_board_parameters(self):
        """Test exception raising on invalid size or board type selection."""
        print("\n--- Running Test: Invalid Board Parameters ---")
        print("[INFO] Attempting to create 5x5 board...")
        with self.assertRaises(ValueError):
            PegSolitaireLogic(size=5, board_type=BoardType.ENGLISH)
        print("[INFO] Caught expected ValueError for size=5.")
            
        print("[INFO] Attempting to create Hexagon board...")
        with self.assertRaises(ValueError):
            PegSolitaireLogic(size=7, board_type="Hexagon")
        print("[INFO] Caught expected ValueError for Hexagon type.")
        print("[SUCCESS] Invalid board parameter checks passed.")

    # -------------------------------------------------------------
    # User Story 3: Move Execution Tests
    # -------------------------------------------------------------
    def test_valid_move_execution(self):
        """Test executing a valid jump move (removing skipped peg and placing at destination)."""
        print("\n--- Running Test: Valid Move Execution ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # Valid initial move: jump from (5,3) over (4,3) to empty center (3,3)
        start_pos = (5, 3)
        end_pos = (3, 3)
        
        valid_destinations = game.get_valid_moves(start_pos)
        print(f"[INFO] Valid destinations from {start_pos}: {valid_destinations}")
        self.assertIn(end_pos, valid_destinations)
        
        print(f"[INFO] Executing move: {start_pos} -> {end_pos}")
        success = game.make_move(start_pos, end_pos)
        self.assertTrue(success)
        
        # Check board status post-move
        print(f"[INFO] Post-move status -> Start (5, 3): {game.grid[5][3]} (Expected: 0), Jumped (4, 3): {game.grid[4][3]} (Expected: 0), Target (3, 3): {game.grid[3][3]} (Expected: 1)")
        self.assertEqual(game.grid[5][3], 0)  # Start square now empty
        self.assertEqual(game.grid[4][3], 0)  # Jumped peg removed
        self.assertEqual(game.grid[3][3], 1)  # Target square now has peg
        print("[SUCCESS] Valid move execution passed.")

    def test_invalid_move_execution(self):
        """Test that invalid jumps are rejected and leave board unchanged."""
        print("\n--- Running Test: Invalid Move Execution ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # Attempt illegal diagonal move or jump over empty space
        print("[INFO] Executing illegal move: (2, 2) -> (3, 3)")
        success = game.make_move((2, 2), (3, 3))
        self.assertFalse(success)
        print("[INFO] Move correctly rejected.")
        
        # Attempt jump to an occupied cell
        print("[INFO] Executing jump to occupied cell: (0, 2) -> (2, 2)")
        success = game.make_move((0, 2), (2, 2))
        self.assertFalse(success)
        print("[INFO] Move correctly rejected.")
        print("[SUCCESS] Invalid move execution checks passed.")

    # -------------------------------------------------------------
    # User Story 4: Game Over & Scoring Tests
    # -------------------------------------------------------------
    def test_has_any_valid_moves(self):
        """Test detection of playable state vs stuck board state."""
        print("\n--- Running Test: Game Active / Game Over Detection ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # New game should have valid moves
        has_moves = game.has_any_valid_moves()
        print(f"[INFO] New game has valid moves: {has_moves} (Expected: True)")
        self.assertTrue(has_moves)
        
        # Clear all pegs to simulate no valid moves
        for r in range(7):
            for c in range(7):
                if game.grid[r][c] == 1:
                    game.grid[r][c] = 0
                    
        has_moves = game.has_any_valid_moves()
        print(f"[INFO] Empty board has valid moves: {has_moves} (Expected: False)")
        self.assertFalse(has_moves)
        print("[SUCCESS] Game over detection passed.")

    def test_scoring_and_win_condition(self):
        """Test score calculation for non-win and win scenarios."""
        print("\n--- Running Test: Scoring and Win Condition ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # Initial score check (32 pegs, center empty -> score -32)
        score, pegs_left, won = game.calculate_score()
        print(f"[INFO] Initial Game -> Score: {score}, Pegs Left: {pegs_left}, Won: {won}")
        self.assertEqual(score, -32)
        self.assertEqual(pegs_left, 32)
        self.assertFalse(won)
        
        # Clear board except for 1 peg in the center (Win state)
        for r in range(7):
            for c in range(7):
                if game.grid[r][c] != -1:
                    game.grid[r][c] = 0
        game.grid[3][3] = 1
        
        score, pegs_left, won = game.calculate_score()
        print(f"[INFO] Winning Game -> Score: {score}, Pegs Left: {pegs_left}, Won: {won}")
        self.assertEqual(score, 0)
        self.assertEqual(pegs_left, 1)
        self.assertTrue(won)
        print("[SUCCESS] Scoring and win condition passed.")

if __name__ == '__main__':
=======
import unittest
from logic import PegSolitaireLogic, BoardType

class TestPegSolitaireLogic(unittest.TestCase):
    """
    Unit test suite for PegSolitaireLogic class.
    Tests core requirements outlined in Sprint 2:
    - User Story 1: Choose board size and type
    - User Story 2: Start a new game with chosen size/type
    - User Story 3: Making a valid or invalid move
    - User Story 4: Checking game over status and score calculation
    """

    # -------------------------------------------------------------
    # User Story 1 & 2: Board Selection & Initialization Tests
    # -------------------------------------------------------------
    def test_english_7x7_board_initialization(self):
        """Test English 7x7 board layout: corner bounds, initial peg count, and center hole."""
        print("\n--- Running Test: English 7x7 Board Initialization ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # English 7x7 removes 2x2 corners -> 33 playable cells total
        playable_cells = [(r, c) for r in range(7) for c in range(7) if game.grid[r][c] != -1]
        print(f"[INFO] Playable cells count: {len(playable_cells)} (Expected: 33)")
        self.assertEqual(len(playable_cells), 33)
        
        # Center cell (3,3) must be empty (0)
        print(f"[INFO] Center cell (3, 3) state: {game.grid[3][3]} (Expected: 0)")
        self.assertEqual(game.grid[3][3], 0)
        
        # Total starting pegs should be 32
        _, total_pegs, _ = game.calculate_score()
        print(f"[INFO] Starting peg count: {total_pegs} (Expected: 32)")
        self.assertEqual(total_pegs, 32)
        print("[SUCCESS] English 7x7 initialization passed.")

    def test_european_7x7_board_initialization(self):
        """Test European 7x7 board layout includes inner corner holes."""
        print("\n--- Running Test: European 7x7 Board Initialization ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.EUROPEAN)
        
        # European 7x7 adds back 4 inner corner positions -> 37 playable cells total
        playable_cells = [(r, c) for r in range(7) for c in range(7) if game.grid[r][c] != -1]
        print(f"[INFO] Playable cells count: {len(playable_cells)} (Expected: 37)")
        self.assertEqual(len(playable_cells), 37)
        
        # Verify specific European inner corner cell is valid and filled with a peg
        print(f"[INFO] European inner corner cell (1, 1) state: {game.grid[1][1]} (Expected: 1)")
        self.assertEqual(game.grid[1][1], 1)
        self.assertEqual(game.grid[3][3], 0)
        print("[SUCCESS] European 7x7 initialization passed.")

    def test_invalid_board_parameters(self):
        """Test exception raising on invalid size or board type selection."""
        print("\n--- Running Test: Invalid Board Parameters ---")
        print("[INFO] Attempting to create 5x5 board...")
        with self.assertRaises(ValueError):
            PegSolitaireLogic(size=5, board_type=BoardType.ENGLISH)
        print("[INFO] Caught expected ValueError for size=5.")
            
        print("[INFO] Attempting to create Hexagon board...")
        with self.assertRaises(ValueError):
            PegSolitaireLogic(size=7, board_type="Hexagon")
        print("[INFO] Caught expected ValueError for Hexagon type.")
        print("[SUCCESS] Invalid board parameter checks passed.")

    # -------------------------------------------------------------
    # User Story 3: Move Execution Tests
    # -------------------------------------------------------------
    def test_valid_move_execution(self):
        """Test executing a valid jump move (removing skipped peg and placing at destination)."""
        print("\n--- Running Test: Valid Move Execution ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # Valid initial move: jump from (5,3) over (4,3) to empty center (3,3)
        start_pos = (5, 3)
        end_pos = (3, 3)
        
        valid_destinations = game.get_valid_moves(start_pos)
        print(f"[INFO] Valid destinations from {start_pos}: {valid_destinations}")
        self.assertIn(end_pos, valid_destinations)
        
        print(f"[INFO] Executing move: {start_pos} -> {end_pos}")
        success = game.make_move(start_pos, end_pos)
        self.assertTrue(success)
        
        # Check board status post-move
        print(f"[INFO] Post-move status -> Start (5, 3): {game.grid[5][3]} (Expected: 0), Jumped (4, 3): {game.grid[4][3]} (Expected: 0), Target (3, 3): {game.grid[3][3]} (Expected: 1)")
        self.assertEqual(game.grid[5][3], 0)  # Start square now empty
        self.assertEqual(game.grid[4][3], 0)  # Jumped peg removed
        self.assertEqual(game.grid[3][3], 1)  # Target square now has peg
        print("[SUCCESS] Valid move execution passed.")

    def test_invalid_move_execution(self):
        """Test that invalid jumps are rejected and leave board unchanged."""
        print("\n--- Running Test: Invalid Move Execution ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # Attempt illegal diagonal move or jump over empty space
        print("[INFO] Executing illegal move: (2, 2) -> (3, 3)")
        success = game.make_move((2, 2), (3, 3))
        self.assertFalse(success)
        print("[INFO] Move correctly rejected.")
        
        # Attempt jump to an occupied cell
        print("[INFO] Executing jump to occupied cell: (0, 2) -> (2, 2)")
        success = game.make_move((0, 2), (2, 2))
        self.assertFalse(success)
        print("[INFO] Move correctly rejected.")
        print("[SUCCESS] Invalid move execution checks passed.")

    # -------------------------------------------------------------
    # User Story 4: Game Over & Scoring Tests
    # -------------------------------------------------------------
    def test_has_any_valid_moves(self):
        """Test detection of playable state vs stuck board state."""
        print("\n--- Running Test: Game Active / Game Over Detection ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # New game should have valid moves
        has_moves = game.has_any_valid_moves()
        print(f"[INFO] New game has valid moves: {has_moves} (Expected: True)")
        self.assertTrue(has_moves)
        
        # Clear all pegs to simulate no valid moves
        for r in range(7):
            for c in range(7):
                if game.grid[r][c] == 1:
                    game.grid[r][c] = 0
                    
        has_moves = game.has_any_valid_moves()
        print(f"[INFO] Empty board has valid moves: {has_moves} (Expected: False)")
        self.assertFalse(has_moves)
        print("[SUCCESS] Game over detection passed.")

    def test_scoring_and_win_condition(self):
        """Test score calculation for non-win and win scenarios."""
        print("\n--- Running Test: Scoring and Win Condition ---")
        game = PegSolitaireLogic(size=7, board_type=BoardType.ENGLISH)
        
        # Initial score check (32 pegs, center empty -> score -32)
        score, pegs_left, won = game.calculate_score()
        print(f"[INFO] Initial Game -> Score: {score}, Pegs Left: {pegs_left}, Won: {won}")
        self.assertEqual(score, -32)
        self.assertEqual(pegs_left, 32)
        self.assertFalse(won)
        
        # Clear board except for 1 peg in the center (Win state)
        for r in range(7):
            for c in range(7):
                if game.grid[r][c] != -1:
                    game.grid[r][c] = 0
        game.grid[3][3] = 1
        
        score, pegs_left, won = game.calculate_score()
        print(f"[INFO] Winning Game -> Score: {score}, Pegs Left: {pegs_left}, Won: {won}")
        self.assertEqual(score, 0)
        self.assertEqual(pegs_left, 1)
        self.assertTrue(won)
        print("[SUCCESS] Scoring and win condition passed.")

if __name__ == '__main__':
>>>>>>> ab88ea8a43291343d7da347c2625f3fb9310e983
    unittest.main()