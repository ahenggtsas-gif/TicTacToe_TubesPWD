"""
Contoh Guided: Game Othello (Reversi) 8x8 dengan easyAI
Mata Kuliah Pengantar Kecerdasan Buatan, S1 Informatika UAJY

Kode ini contoh struktur program untuk tugas besar.
Pelajari alurnya, lalu terapkan pada game pilihan kelompok kalian.

Konvensi papan
    Simbol 1 untuk Player 1, simbol 2 untuk Player 2, titik untuk sel kosong.
    Kolom memakai huruf A sampai H, baris memakai angka 1 sampai 8.
    Input berupa huruf kolom diikuti angka baris, contoh: D3

Library: easyAI==2.0.12
"""

import os
import time

from easyAI import TwoPlayerGame, Human_Player, AI_Player, Negamax, SSS


# ===================================================================
# KONSTANTA
# ===================================================================

BOARD_SIZE = 8
EMPTY = "."
COLUMN_LETTERS = "ABCDEFGH"

# Delapan arah pemeriksaan: (perubahan baris, perubahan kolom)
DIRECTIONS = [
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1),
]

# Tingkat kesulitan ditentukan oleh kedalaman pencarian (depth)
DIFFICULTY_LEVELS = {
    "1": ("Mudah", 2),
    "2": ("Sedang", 4),
    "3": ("Sulit", 6),
}

# Nilai posisi akhir. Harus lebih kecil dari win_score bawaan SSS (100000).
WIN_SCORE = 1000

# Bobot tiap sel untuk fungsi evaluasi.
# Sudut paling berharga karena bidak di sudut tidak bisa dibalik lagi.
# Sel di samping sudut bernilai negatif karena memberi lawan jalan ke sudut.
POSITION_WEIGHTS = [
    [100, -20, 10,  5,  5, 10, -20, 100],
    [-20, -50, -2, -2, -2, -2, -50, -20],
    [ 10,  -2,  1,  1,  1,  1,  -2,  10],
    [  5,  -2,  1,  0,  0,  1,  -2,   5],
    [  5,  -2,  1,  0,  0,  1,  -2,   5],
    [ 10,  -2,  1,  1,  1,  1,  -2,  10],
    [-20, -50, -2, -2, -2, -2, -50, -20],
    [100, -20, 10,  5,  5, 10, -20, 100],
]

AI_VS_AI_DELAY_SECONDS = 0.5


# ===================================================================
# FUNGSI BANTU KOORDINAT
# ===================================================================

def to_coordinate(row, col):
    """Mengubah indeks (row, col) menjadi teks koordinat, contoh (2, 3) menjadi 'D3'."""
    return f"{COLUMN_LETTERS[col]}{row + 1}"


def parse_coordinate(text):
    """
    Mengubah teks koordinat seperti 'D3' menjadi indeks (row, col).
    Mengembalikan None jika format teks tidak valid.
    """
    text = text.strip().upper()
    if len(text) < 2:
        return None

    column_letter, row_text = text[0], text[1:]
    if column_letter not in COLUMN_LETTERS or not row_text.isdigit():
        return None

    row = int(row_text) - 1
    col = COLUMN_LETTERS.index(column_letter)
    if not (0 <= row < BOARD_SIZE):
        return None
    return row, col


def is_inside_board(row, col):
    """True jika indeks (row, col) berada di dalam papan."""
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def opponent_of(player_symbol):
    """Mengembalikan simbol lawan dari simbol pemain."""
    return "2" if player_symbol == "1" else "1"


# ===================================================================
# KELAS GAME
# ===================================================================

class Othello(TwoPlayerGame):
    """
    Representasi game Othello untuk easyAI.

    easyAI membutuhkan method berikut:
        possible_moves  daftar langkah legal (move generator)
        make_move       menerapkan satu langkah (result)
        is_over         terminal test
        lose            apakah pemain yang sedang giliran kalah
        scoring         fungsi evaluasi dari sudut pandang pemain yang sedang giliran

    Seluruh keadaan game disimpan di atribut objek, karena easyAI
    menyalin objek ini saat menelusuri pohon permainan.
    """

    def __init__(self, players):
        """Initial state: papan kosong dengan empat bidak di tengah."""
        self.players = players
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]

        # Posisi awal standar. Player 1 jalan lebih dulu.
        self.board[3][3] = "2"  # D4
        self.board[3][4] = "1"  # E4
        self.board[4][3] = "1"  # D5
        self.board[4][4] = "2"  # E5

        self.current_player = 1

    # ---------------------------------------------------------------
    # Atribut bantu
    # ---------------------------------------------------------------

    @property
    def player_symbol(self):
        """Simbol pemain yang sedang giliran ('1' atau '2')."""
        return str(self.current_player)

    # ---------------------------------------------------------------
    # Aturan permainan
    # ---------------------------------------------------------------

    def pieces_to_flip(self, row, col, player_symbol):
        """
        Mengembalikan daftar bidak lawan yang terbalik jika player_symbol
        menaruh bidak di (row, col). Daftar kosong berarti langkah tidak sah.
        """
        if self.board[row][col] != EMPTY:
            return []

        opponent_symbol = opponent_of(player_symbol)
        flipped_pieces = []

        for row_step, col_step in DIRECTIONS:
            pieces_in_line = []
            current_row, current_col = row + row_step, col + col_step

            # Kumpulkan bidak lawan yang berderet ke arah ini
            while (is_inside_board(current_row, current_col)
                   and self.board[current_row][current_col] == opponent_symbol):
                pieces_in_line.append((current_row, current_col))
                current_row += row_step
                current_col += col_step

            # Deretan sah jika diapit bidak sendiri di ujungnya
            if (pieces_in_line
                    and is_inside_board(current_row, current_col)
                    and self.board[current_row][current_col] == player_symbol):
                flipped_pieces.extend(pieces_in_line)

        return flipped_pieces

    def is_legal_move(self, row, col, player_symbol):
        """
        True jika player_symbol boleh menaruh bidak di (row, col).
        Berhenti di arah pertama yang sah, jadi lebih cepat dari pieces_to_flip.
        """
        if self.board[row][col] != EMPTY:
            return False

        opponent_symbol = opponent_of(player_symbol)
        for row_step, col_step in DIRECTIONS:
            current_row, current_col = row + row_step, col + col_step
            found_opponent = False

            while (is_inside_board(current_row, current_col)
                   and self.board[current_row][current_col] == opponent_symbol):
                found_opponent = True
                current_row += row_step
                current_col += col_step

            if (found_opponent
                    and is_inside_board(current_row, current_col)
                    and self.board[current_row][current_col] == player_symbol):
                return True
        return False

    def has_legal_move(self, player_symbol):
        """True jika player_symbol punya minimal satu langkah legal."""
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                if self.is_legal_move(row, col, player_symbol):
                    return True
        return False

    def legal_moves_for(self, player_symbol):
        """
        Daftar koordinat legal untuk simbol pemain tertentu.
        Daftar diurutkan dari sel berbobot tinggi (sudut) ke rendah, supaya
        pemangkasan alpha beta lebih sering terjadi dan pencarian lebih cepat.
        """
        legal_cells = [
            (row, col)
            for row in range(BOARD_SIZE)
            for col in range(BOARD_SIZE)
            if self.is_legal_move(row, col, player_symbol)
        ]
        legal_cells.sort(key=lambda cell: POSITION_WEIGHTS[cell[0]][cell[1]], reverse=True)
        return [to_coordinate(row, col) for row, col in legal_cells]

    def possible_moves(self):
        """
        Move generator. Jika pemain tidak punya langkah legal tetapi game
        belum selesai, satu satunya langkah adalah 'pass'.
        """
        legal_moves = self.legal_moves_for(self.player_symbol)
        return legal_moves if legal_moves else ["pass"]

    def make_move(self, move):
        """Result: menaruh bidak lalu membalik bidak lawan yang terapit."""
        if move == "pass":
            return

        row, col = parse_coordinate(move)
        flipped_pieces = self.pieces_to_flip(row, col, self.player_symbol)

        self.board[row][col] = self.player_symbol
        for flip_row, flip_col in flipped_pieces:
            self.board[flip_row][flip_col] = self.player_symbol

    def count_pieces(self):
        """Mengembalikan (jumlah bidak Player 1, jumlah bidak Player 2)."""
        player1_count = sum(row.count("1") for row in self.board)
        player2_count = sum(row.count("2") for row in self.board)
        return player1_count, player2_count

    def is_over(self):
        """Terminal test: game selesai jika kedua pemain tidak punya langkah legal."""
        return not self.has_legal_move("1") and not self.has_legal_move("2")

    def winner(self):
        """Mengembalikan 1, 2, atau 0 (seri). Hanya bermakna setelah game selesai."""
        player1_count, player2_count = self.count_pieces()
        if player1_count > player2_count:
            return 1
        if player2_count > player1_count:
            return 2
        return 0

    def lose(self):
        """True jika game selesai dan pemain yang sedang giliran kalah."""
        return self.is_over() and self.winner() not in (0, self.current_player)

    # ---------------------------------------------------------------
    # Fungsi evaluasi
    # ---------------------------------------------------------------

    def scoring(self):
        """
        Utility function dari sudut pandang pemain yang sedang giliran.
        Nilai positif berarti posisi menguntungkan pemain ini.

        Posisi akhir dinilai WIN_SCORE (menang), minus WIN_SCORE (kalah), atau 0 (seri).
        Posisi yang belum selesai dinilai dengan bobot sel (POSITION_WEIGHTS).
        """
        player_symbol = self.player_symbol
        opponent_symbol = opponent_of(player_symbol)

        if self.is_over():
            game_winner = self.winner()
            if game_winner == 0:
                return 0
            return WIN_SCORE if game_winner == self.current_player else -WIN_SCORE

        positional_score = 0
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                cell = self.board[row][col]
                if cell == player_symbol:
                    positional_score += POSITION_WEIGHTS[row][col]
                elif cell == opponent_symbol:
                    positional_score -= POSITION_WEIGHTS[row][col]
        return positional_score

    # ---------------------------------------------------------------
    # Tampilan
    # ---------------------------------------------------------------

    def show(self):
        """Menampilkan papan beserta jumlah bidak tiap pemain."""
        print("\n  " + " ".join(COLUMN_LETTERS))
        for row_index, row in enumerate(self.board):
            print(f"{row_index + 1} " + " ".join(row))

        player1_count, player2_count = self.count_pieces()
        print(f"\nBidak  Player 1: {player1_count}  |  Player 2: {player2_count}")


# ===================================================================
# INPUT PENGGUNA
# ===================================================================

def clear_screen():
    """Membersihkan layar konsol sesuai sistem operasi."""
    os.system("cls" if os.name == "nt" else "clear")


def ask_human_move(game):
    """Meminta input langkah dari manusia sampai inputnya sah."""
    legal_moves = game.possible_moves()
    print(f"Langkah legal: {', '.join(legal_moves)}")

    while True:
        move = input(f"Player {game.current_player}, masukkan langkah (contoh D3): ").strip().upper()
        if move in legal_moves:
            return move
        if parse_coordinate(move) is None:
            print("Format salah. Ketik huruf kolom lalu angka baris, contoh D3.")
        else:
            print("Langkah tidak sah. Pilih salah satu langkah legal di atas.")


def choose_difficulty():
    """Menampilkan pilihan tingkat kesulitan dan mengembalikan (nama, depth)."""
    print("\nPilih tingkat kesulitan:")
    for key, (level_name, depth) in DIFFICULTY_LEVELS.items():
        print(f"{key}. {level_name} (depth {depth})")

    while True:
        choice = input("Pilihan: ").strip()
        if choice in DIFFICULTY_LEVELS:
            return DIFFICULTY_LEVELS[choice]
        print("Pilihan tidak tersedia. Ketik 1, 2, atau 3.")


# ===================================================================
# ALUR PERMAINAN
# ===================================================================

def play_game(game, player_names, delay_seconds=0.0):
    """
    Menjalankan satu game sampai selesai.
    player_names berisi nama tampilan untuk Player 1 dan Player 2.
    """
    move_number = 1

    while not game.is_over():
        current_name = player_names[game.current_player - 1]
        print(f"\n=== Giliran Player {game.current_player} ({current_name}) ===")
        game.show()

        current_player_object = game.players[game.current_player - 1]
        move = game.possible_moves()[0]

        if move == "pass":
            print(f"\nPlayer {game.current_player} tidak punya langkah legal. Giliran dilewati.")
        else:
            if isinstance(current_player_object, Human_Player):
                move = ask_human_move(game)
            else:
                start_time = time.time()
                move = current_player_object.ask_move(game)
                thinking_seconds = time.time() - start_time
                print(f"\nAI berpikir {thinking_seconds:.2f} detik")

            print(f"Langkah #{move_number}: Player {game.current_player} memilih {move}")
            game.make_move(move)
            move_number += 1

        game.switch_player()
        if delay_seconds:
            time.sleep(delay_seconds)

    show_result(game)


def show_result(game):
    """Menampilkan papan akhir, skor, dan pemenang."""
    print("\n=== GAME SELESAI ===")
    game.show()

    game_winner = game.winner()
    if game_winner == 0:
        print("Hasil: Seri")
    else:
        print(f"Pemenang: Player {game_winner}")


def play_human_vs_ai():
    """Mode Human vs AI. Player 1 manusia, Player 2 AI dengan Negamax."""
    level_name, depth = choose_difficulty()
    print(f"\nHuman vs AI | Tingkat {level_name} | Negamax depth {depth}")

    players = [Human_Player(), AI_Player(Negamax(depth))]
    game = Othello(players)
    play_game(game, ["Manusia", f"Negamax depth {depth}"])


def play_ai_vs_ai():
    """Mode AI vs AI. Player 1 memakai Negamax, Player 2 memakai SSS, dengan depth yang sama."""
    level_name, depth = choose_difficulty()
    print(f"\nAI vs AI | Tingkat {level_name} | Negamax vs SSS, depth {depth}")

    players = [AI_Player(Negamax(depth)), AI_Player(SSS(depth))]
    game = Othello(players)
    play_game(
        game,
        [f"Negamax depth {depth}", f"SSS depth {depth}"],
        delay_seconds=AI_VS_AI_DELAY_SECONDS,
    )


# ===================================================================
# MENU UTAMA
# ===================================================================

def main_menu():
    """Menu utama aplikasi. Berulang sampai pengguna memilih Keluar."""
    menu_actions = {
        "1": play_human_vs_ai,
        "2": play_ai_vs_ai,
    }

    while True:
        print("\n========== GAME OTHELLO ==========")
        print("1. Human vs AI")
        print("2. AI vs AI")
        print("3. Keluar")
        choice = input("Pilih menu: ").strip()

        if choice == "3":
            print("Terima kasih sudah bermain.")
            break
        if choice in menu_actions:
            clear_screen()
            menu_actions[choice]()
            input("\nTekan Enter untuk kembali ke menu...")
            clear_screen()
        else:
            print("Pilihan tidak tersedia. Ketik 1, 2, atau 3.")


if __name__ == "__main__":
    try:
        main_menu()
    except (KeyboardInterrupt, EOFError):
        # Keluar dengan rapi saat pengguna menekan Ctrl+C atau input ditutup
        print("\nProgram dihentikan.")
