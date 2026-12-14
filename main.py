# Tugas Besar Pengantar Kecerdasan Buatan
# Kelas D
# 1. Derren Yip Daniel - 250713217
# 2. Tristan Hengtie Linardi - 250713174

"""
Game Tic-Tac-Toe 5x5 berbasis konsol menggunakan library easyAI.
Pemain yang lebih dulu menyusun 4 bidak segaris (mendatar, tegak, atau diagonal)
keluar sebagai pemenang.
"""

import time
from easyAI import AI_Player, Human_Player, Negamax, SSS, TwoPlayerGame


# =====================================================================
# 1. KONSTANTA & PENGATURAN DASAR GAME
# =====================================================================

BOARD_SIZE = 5                 # Ukuran papan 5x5
COLUMN_LETTERS = "ABCDE"       # Label kolom dari kiri ke kanan
EMPTY = "."                    # Simbol untuk kotak yang masih kosong
TARGET = 4                     # Jumlah bidak segaris yang dibutuhkan untuk menang

# Empat arah pengecekan garis kemenangan: kanan, bawah, diagonal kanan-bawah, diagonal kiri-bawah
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))

# Pilihan tingkat kesulitan beserta kedalaman berpikir AI (depth)
DIFFICULTY_LEVELS = (
    ("Mudah", 2),
    ("Sedang", 3),
    ("Sulit", 4),
)

DELAY_SECONDS = 0.5            # Jeda antar giliran supaya jalannya permainan enak dibaca

# Poin evaluasi berdasarkan banyaknya bidak sendiri dalam satu garis berisi 4 kotak
# Contoh: punya 3 bidak segaris tanpa terhalang lawan bernilai 100 poin
LINE_POINTS = (0, 1, 10, 100)

# Nilai posisi menang. Wajib di bawah 100.000 agar algoritma SSS pada easyAI berjalan normal
WIN_SCORE = 10_000


# =====================================================================
# 2. FUNGSI BANTU KOORDINAT & POLA KEMENANGAN
# =====================================================================

def to_coordinate(row, col):
    """Mengubah indeks baris & kolom (mulai dari 0) menjadi teks koordinat, misal (2, 2) -> 'C3'."""
    return f"{COLUMN_LETTERS[col]}{row + 1}"


def parse_coordinate(text):
    """
    Mengubah input teks dari pemain (misal 'C3') menjadi indeks (baris, kolom).
    Mengembalikan None jika format input salah atau di luar papan A1-E5.
    """
    text = text.strip().upper()
    if len(text) != 2 or text[0] not in COLUMN_LETTERS or text[1] not in "12345":
        return None
    return int(text[1]) - 1, COLUMN_LETTERS.index(text[0])


def build_lines():
    """
    Mencari dan menyimpan semua kemungkinan kombinasi 4 kotak segaris di papan 5x5.
    Dihitung sekali di awal program supaya pengecekan menang dan skor berjalan cepat.
    """
    lines = []
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            for dr, dc in DIRECTIONS:
                end_row = row + (TARGET - 1) * dr
                end_col = col + (TARGET - 1) * dc
                # Pastikan ujung garis ke-4 masih berada di dalam batas papan
                if 0 <= end_row < BOARD_SIZE and 0 <= end_col < BOARD_SIZE:
                    line = tuple((row + i * dr, col + i * dc) for i in range(TARGET))
                    lines.append(line)
    return tuple(lines)


# Daftar seluruh 28 kombinasi garis kemenangan yang mungkin terjadi
LINES = build_lines()

# Mengurutkan semua koordinat papan dari kotak tengah (C3) menyebar ke pinggir.
# Tujuannya agar AI memeriksa posisi tengah yang strategis lebih dulu,
# sehingga pemangkasan cabang (alpha-beta pruning) lebih sering terjadi dan AI berpikir lebih cepat.
CENTER = BOARD_SIZE // 2
MOVE_ORDER = sorted(
    ((r, c) for r in range(BOARD_SIZE) for c in range(BOARD_SIZE)),
    key=lambda cell: (cell[0] - CENTER) ** 2 + (cell[1] - CENTER) ** 2,
)


# =====================================================================
# 3. KELAS UTAMA GAME (ATURAN PERMAINAN UNTUK easyAI)
# =====================================================================

class TicTacToe(TwoPlayerGame):
    """
    Representasi permainan Tic-Tac-Toe 5x5 yang mewarisi TwoPlayerGame dari easyAI.
    Berisi 5 komponen wajib pencarian AI: kondisi awal, daftar langkah legal,
    eksekusi langkah, pengecekan selesai/kalah, dan fungsi penilaian papan.
    """

    def __init__(self, players):
        """Menyiapkan papan kosong 5x5 dan mengatur Player 1 sebagai jalan pertama."""
        self.players = players
        self.current_player = 1
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]

    def possible_moves(self):
        """
        Mengembalikan daftar semua sel kosong yang boleh dipilih (berurutan dari tengah ke tepi).
        Jika sudah ada pemenang, kembalikan daftar kosong.
        """
        if self.winning_line():
            return []
        return [to_coordinate(r, c) for r, c in MOVE_ORDER if self.board[r][c] == EMPTY]

    def make_move(self, move):
        """Menaruh bidak milik pemain yang sedang giliran ke koordinat yang dipilih."""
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
        """
        Menghapus kembali bidak dari papan.
        Dipakai otomatis oleh easyAI saat membatalkan langkah simulasi di pohon pencarian.
        """
        row, col = parse_coordinate(move)
        self.board[row][col] = EMPTY

    def winning_line(self):
        """Mengecek apakah ada 4 bidak yang sama dalam satu garis. Jika ada, kembalikan koordinatnya."""
        for line in LINES:
            row, col = line[0]
            first = self.board[row][col]
            if first != EMPTY and all(self.board[r][c] == first for r, c in line[1:]):
                return line
        return ()

    def winner(self):
        """Mengembalikan nomor pemain pemenang (1 atau 2), atau 0 jika belum ada yang menang."""
        line = self.winning_line()
        if not line:
            return 0
        row, col = line[0]
        return int(self.board[row][col])

    def is_over(self):
        """Permainan berakhir jika sudah ada pemenang ATAU semua kotak di papan sudah penuh."""
        return bool(self.winning_line()) or all(EMPTY not in row for row in self.board)

    def lose(self):
        """Mengembalikan True jika pemain yang sedang giliran saat ini sudah kalah."""
        return self.winner() == self.opponent_index

    def scoring(self):
        """
        Fungsi evaluasi (heuristic) untuk menilai kondisi papan dari sudut pandang pemain aktif.
        Semakin besar nilai positifnya, semakin menguntungkan posisi tersebut bagi pemain aktif.
        """
        winner = self.winner()
        if winner:
            # Tambahan bonus dari sisa kotak kosong membuat AI memilih menang secepat mungkin
            # dan menunda kekalahan selama mungkin jika terdesak.
            score = WIN_SCORE + 2 * sum(row.count(EMPTY) for row in self.board)
            return score if winner == self.current_player else -score

        mine, other = str(self.current_player), str(self.opponent_index)
        score = 0

        # Hitung potensi dari setiap garis 4-kotak di papan
        for line in LINES:
            cells = [self.board[r][c] for r, c in line]
            # Garis hanya bernilai jika belum terblokir oleh bidak lawan
            if other not in cells:
                score += LINE_POINTS[cells.count(mine)]
            elif mine not in cells:
                score -= LINE_POINTS[cells.count(other)]
        return score

    def show(self):
        """Menampilkan kondisi papan 5x5 beserta label kolom A-E dan baris 1-5 di konsol."""
        print("\n     " + "   ".join(COLUMN_LETTERS))
        for number, row in enumerate(self.board, start=1):
            print(f" {number}   " + "   ".join(row))
        print()


# =====================================================================
# 4. ANTARMUKA PENGGUNA, MENU & ALUR PERMAINAN
# =====================================================================

def choose_option(title, options):
    """Menampilkan daftar menu bernomor dan memastikan pengguna memilih angka yang valid."""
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
    """Meminta pengguna memilih tingkat kesulitan (Mudah, Sedang, atau Sulit)."""
    labels = [f"{name} (depth {depth})" for name, depth in DIFFICULTY_LEVELS]
    return DIFFICULTY_LEVELS[choose_option("Tingkat kesulitan", labels)]


def ask_human_move(game):
    """Meminta input koordinat langkah dari pemain manusia sampai koordinatnya valid dan kosong."""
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
    """Menampilkan papan akhir beserta informasi pemenang dan koordinat garis kemenangannya."""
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
    """Menjalankan satu pertandingan penuh dari giliran pertama hingga permainan selesai."""
    turn = 1
    while not game.is_over():
        number = game.current_player
        print(f"\n--- Giliran {turn:02d} | Player {number} ({names[number - 1]}) ---")
        game.show()

        if isinstance(game.player, Human_Player):
            move = ask_human_move(game)
            print(f"Player {number} memilih {move}.")
        else:
            # Ukur durasi berpikir AI dalam detik untuk ditampilkan di konsol
            start = time.perf_counter()
            move = game.player.ask_move(game)
            elapsed = time.perf_counter() - start
            print(f"Player {number} memilih {move} | Waktu berpikir: {elapsed:.4f} detik")

        # Terapkan langkah ke papan lalu otomatis pindah giliran ke pemain berikutnya
        game.play_move(move)
        turn += 1
        time.sleep(DELAY_SECONDS)

    show_result(game, names)


def start_game(human_first):
    """Menyiapkan agen pemain (Manusia/Negamax/SSS) dan tingkat kesulitan sebelum mulai bermain."""
    if human_first:
        # Mode Human vs AI: pengguna bebas memilih algoritma lawan (Negamax atau SSS)
        choice = choose_option("Algoritma Player 2", ["Negamax", "SSS"])
        opponent = (Negamax, SSS)[choice]
    else:
        # Mode AI vs AI: sesuai ketentuan, Player 1 = Negamax dan Player 2 = SSS
        opponent = SSS

    level, depth = choose_difficulty()
    first = Human_Player() if human_first else AI_Player(Negamax(depth))
    second = AI_Player(opponent(depth))
    names = ("Manusia" if human_first else "Negamax", opponent.__name__)

    print(f"\n{names[0]} vs {names[1]} | {level} | depth {depth}")
    print("Menang dengan 4 bidak berurutan mendatar, tegak, atau diagonal.")
    play_game(TicTacToe([first, second]), names)


def main_menu():
    """Menu utama program yang terus berulang sampai pengguna memilih Keluar."""
    while True:
        choice = choose_option(
            "======== TIC-TAC-TOE 5x5 ========",
            ["AI vs AI", "Human vs AI", "Keluar"],
        )
        if choice == 2:
            print("Terima kasih sudah bermain.")
            return
        start_game(human_first=(choice == 1))
        input("\nTekan Enter untuk kembali ke menu utama...")


# =====================================================================
# 5. TITIK MULAI EKSEKUSI PROGRAM
# =====================================================================

if __name__ == "__main__":
    try:
        main_menu()
    except (KeyboardInterrupt, EOFError):
        # Menangani keluar paksa (Ctrl+C) secara rapi tanpa pesan error traceback
        print("\nPermainan dihentikan.")
        