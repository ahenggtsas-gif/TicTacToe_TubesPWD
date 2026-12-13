# Tugas Besar Pengantar Kecerdasan Buatan 
# Kelas D
# 1. Derren Yip Daniel - 250713217
# 2. Tristan Hengtie Linardi - 250713174 


"""Tic-Tac-Toe 5x5 di konsol. Empat bidak segaris memenangkan permainan."""

import time

from easyAI import AI_Player, Human_Player, Negamax, SSS, TwoPlayerGame


BOARD_SIZE = 5
COLUMN_LETTERS = "ABCDE"
EMPTY = "."
TARGET = 4
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
DIFFICULTY_LEVELS = (("Mudah", 2), ("Sedang", 3), ("Sulit", 4))
DELAY_SECONDS = 0.5

LINE_POINTS = (0, 1, 10, 100)
WIN_SCORE = 10_000


def to_coordinate(row, col):
    """Indeks papan dimulai dari nol. Contoh (2, 2) menjadi C3."""
    return f"{COLUMN_LETTERS[col]}{row + 1}"


def parse_coordinate(text):
    """Terima satu huruf A-E dan satu angka 1-5, atau kembalikan None."""
    text = text.strip().upper()
    if len(text) != 2 or text[0] not in COLUMN_LETTERS or text[1] not in "12345":
        return None
    return int(text[1]) - 1, COLUMN_LETTERS.index(text[0])


def build_lines():
    """Bentuk semua jendela empat sel sekali saja, termasuk diagonal pendek."""
    lines = []
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            for dr, dc in DIRECTIONS:
                end_row = row + (TARGET - 1) * dr
                end_col = col + (TARGET - 1) * dc
                if 0 <= end_row < BOARD_SIZE and 0 <= end_col < BOARD_SIZE:
                    line = tuple((row + i * dr, col + i * dc) for i in range(TARGET))
                    lines.append(line)
    return tuple(lines)


LINES = build_lines()
CENTER = BOARD_SIZE // 2
MOVE_ORDER = sorted(
    ((r, c) for r in range(BOARD_SIZE) for c in range(BOARD_SIZE)),
    key=lambda cell: (cell[0] - CENTER) ** 2 + (cell[1] - CENTER) ** 2,
)


class TicTacToe(TwoPlayerGame):
    """Aturan permainan sekaligus antarmuka pencarian untuk kedua AI."""

    def __init__(self, players):
        self.players = players
        self.current_player = 1
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]

    def possible_moves(self):
        """Coba pusat lebih dulu agar Negamax bisa memangkas cabang lebih awal."""
        if self.winning_line():
            return []
        return [to_coordinate(r, c) for r, c in MOVE_ORDER if self.board[r][c] == EMPTY]

    def make_move(self, move):
        """Pasang satu bidak. easyAI mengganti pemain setelah langkah ini."""
        cell = parse_coordinate(move)
        if cell is None:
            raise ValueError("Gunakan koordinat A1 sampai E5, misalnya C3.")
        row, col = cell
        if self.board[row][col] != EMPTY:
            raise ValueError("Sel sudah terisi. Pilih sel kosong.")
        if self.is_over():
            raise ValueError("Permainan sudah selesai.")
        self.board[row][col] = str(self.current_player)

    def unmake_move(self, move):
        """Batalkan langkah simulasi agar easyAI bisa mencoba cabang lain."""
        row, col = parse_coordinate(move)
        self.board[row][col] = EMPTY

    def winning_line(self):
        """Kembalikan koordinat empat bidak pemenang, atau tuple kosong."""
        for line in LINES:
            row, col = line[0]
            first = self.board[row][col]
            if first != EMPTY and all(self.board[r][c] == first for r, c in line[1:]):
                return line
        return ()

    def winner(self):
        """Nilai 0 berarti belum ada pemain yang membentuk empat berurutan."""
        line = self.winning_line()
        if not line:
            return 0
        row, col = line[0]
        return int(self.board[row][col])

    def is_over(self):
        return bool(self.winning_line()) or all(EMPTY not in row for row in self.board)

    def lose(self):
        return self.winner() == self.opponent_index

    def scoring(self):
        """Skor positif menguntungkan pemain yang sekarang mendapat giliran."""
        winner = self.winner()
        if winner:
            score = WIN_SCORE + 2 * sum(row.count(EMPTY) for row in self.board)
            return score if winner == self.current_player else -score

        mine, other = str(self.current_player), str(self.opponent_index)
        score = 0
        for line in LINES:
            cells = [self.board[r][c] for r, c in line]
            if other not in cells:
                score += LINE_POINTS[cells.count(mine)]
            elif mine not in cells:
                score -= LINE_POINTS[cells.count(other)]
        return score

    def show(self):
        print("\n     " + "   ".join(COLUMN_LETTERS))
        for number, row in enumerate(self.board, start=1):
            print(f" {number}   " + "   ".join(row))
        print()


def choose_option(title, options):
    """Semua menu mengembalikan indeks pilihan, dimulai dari nol."""
    print(f"\n{title}")
    for number, label in enumerate(options, start=1):
        print(f"  {number}. {label}")
    choices = [str(i) for i in range(1, len(options) + 1)]
    while True:
        answer = input("Pilihan > ").strip()
        if answer in choices:
            return choices.index(answer)
        print("Pilihan tidak tersedia. Masukkan salah satu angka di menu.")


def choose_difficulty():
    labels = [f"{name} (depth {depth})" for name, depth in DIFFICULTY_LEVELS]
    return DIFFICULTY_LEVELS[choose_option("Tingkat kesulitan", labels)]


def ask_human_move(game):
    """Ulangi masukan tanpa mengubah giliran jika koordinat tidak sah."""
    legal = game.possible_moves()
    while True:
        move = input("Pilih sel kosong (contoh C3) > ").strip().upper()
        if move in legal:
            return move
        if parse_coordinate(move) is None:
            print("Format salah. Gunakan kolom A-E diikuti baris 1-5.")
        else:
            print(f"{move} sudah terisi. Pilih sel lain.")


def show_result(game, names):
    print("\n========== HASIL AKHIR ==========")
    game.show()
    winner = game.winner()
    if winner:
        print(f"Pemenang: Player {winner} ({names[winner - 1]})")
        coordinates = [to_coordinate(r, c) for r, c in game.winning_line()]
        print("Garis kemenangan:", " - ".join(coordinates))
    else:
        print("Hasil: Seri. Papan penuh tanpa empat bidak berurutan.")


def play_game(game, names):
    turn = 1
    while not game.is_over():
        number = game.current_player
        print(f"\n--- Giliran {turn:02d} | Player {number} ({names[number - 1]}) ---")
        game.show()
        if isinstance(game.player, Human_Player):
            move = ask_human_move(game)
            print(f"Player {number} memilih {move}.")
        else:
            start = time.perf_counter()
            move = game.player.ask_move(game)
            elapsed = time.perf_counter() - start
            print(f"Player {number} memilih {move} | Waktu berpikir: {elapsed:.4f} detik")

        game.play_move(move)
        turn += 1
        time.sleep(DELAY_SECONDS)
    show_result(game, names)


def start_game(human_first):
    if human_first:
        choice = choose_option("Algoritma Player 2", ["Negamax", "SSS"])
        opponent = (Negamax, SSS)[choice]
    else:
        opponent = SSS

    level, depth = choose_difficulty()
    first = Human_Player() if human_first else AI_Player(Negamax(depth))
    second = AI_Player(opponent(depth))
    names = ("Manusia" if human_first else "Negamax", opponent.__name__)
    print(f"\n{names[0]} vs {names[1]} | {level} | depth {depth}")
    print("Menang dengan 4 bidak berurutan mendatar, tegak, atau diagonal.")
    play_game(TicTacToe([first, second]), names)


def main_menu():
    while True:
        choice = choose_option(
            "======== TIC-TAC-TOE 5x5 ========", ["AI vs AI", "Human vs AI", "Keluar"]
        )
        if choice == 2:
            print("Terima kasih sudah bermain.")
            return
        start_game(human_first=(choice == 1))
        input("\nTekan Enter untuk kembali ke menu utama...")


if __name__ == "__main__":
    try:
        main_menu()
    except (KeyboardInterrupt, EOFError):
        print("\nPermainan dihentikan.")
