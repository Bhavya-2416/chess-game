from abc import ABC, abstractmethod
import pygame
import chess

SIZE = 80
BOARD = 640
WIDTH, HEIGHT = 640, 760
BEIGE, BROWN = '#f0d9b5', '#b58863'
IVORY, CHARCOAL = '#fff8e7', '#292522'

class Piece(ABC):
    def __init__(self, color):
        self.__color = color

    @property
    def color(self):
        return self.__color

    @abstractmethod
    def symbol(self):
        pass

    @abstractmethod
    def kind(self):
        pass

    def valid_moves(self, board, square):
        return [m for m in board.legal_moves if m.from_square == square]

    def draw(self, screen, font, center):
        ink = IVORY if self.color else CHARCOAL
        edge = CHARCOAL if self.color else IVORY
        glyph = self.symbol()
        outline = font.render(glyph, True, edge)
        rect = outline.get_rect(center=center)
        for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            screen.blit(outline, rect.move(dx,dy))
        screen.blit(font.render(glyph, True, ink), rect)

class Pawn(Piece):
    def symbol(self): return '♟'
    def kind(self): return chess.PAWN

class Rook(Piece):
    def symbol(self): return '♜'
    def kind(self): return chess.ROOK

class Knight(Piece):
    def symbol(self): return '♞'
    def kind(self): return chess.KNIGHT

class Bishop(Piece):
    def symbol(self): return '♝'
    def kind(self): return chess.BISHOP

class Queen(Piece):
    def symbol(self): return '♛'
    def kind(self): return chess.QUEEN

class King(Piece):
    def symbol(self): return '♚'
    def kind(self): return chess.KING

PIECES = {chess.PAWN: Pawn, chess.ROOK: Rook, chess.KNIGHT: Knight,
          chess.BISHOP: Bishop, chess.QUEEN: Queen, chess.KING: King}

class Player:
    def __init__(self, name, color):
        self.__name = name
        self.__color = color

    @property
    def name(self): return self.__name

    @property
    def color(self): return self.__color

class Board:
    def __init__(self):
        self.__state = chess.Board()

    @property
    def turn(self): return self.__state.turn

    def piece_at(self, square):
        p = self.__state.piece_at(square)
        return PIECES[p.piece_type](p.color) if p else None

    def moves(self, square):
        p = self.piece_at(square)
        return p.valid_moves(self.__state, square) if p else []

    def move(self, move):
        if not self.outcome() and move in self.__state.legal_moves:
            self.__state.push(move)
            return True
        return False

    def undo(self):
        if self.__state.move_stack: self.__state.pop()

    def reset(self): self.__state.reset()
    def outcome(self): return self.__state.outcome()
    def check(self): return self.__state.is_check()
    def can_claim_draw(self): return self.__state.can_claim_draw()

class ChessGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Classic Chess')
        self.clock = pygame.time.Clock()
        path = pygame.font.match_font('segoeuisymbol,dejavusans,applesymbols,freeserif')
        if not path:
            raise RuntimeError('Install a chess-symbol font such as DejaVu Sans.')
        self.piece_font = pygame.font.Font(path, 65)
        self.font = pygame.font.SysFont('arial', 21)
        self.small = pygame.font.SysFont('arial', 15)
        self.board = Board()
        self.players = {True: Player('White', True), False: Player('Black', False)}
        self.selected = None
        self.targets = []
        self.pending = []
        self.claimed = False
        self.undo_button = pygame.Rect(16, 704, 190, 42)
        self.restart_button = pygame.Rect(225, 704, 190, 42)
        self.draw_button = pygame.Rect(434, 704, 190, 42)

    def clear_selection(self):
        self.selected = None
        self.targets = []
        self.pending = []

    def status(self):
        if self.claimed: return 'Draw claimed.'
        result = self.board.outcome()
        if result:
            reason = result.termination.name.replace('_', ' ').title()
            return f'{self.players[result.winner].name} wins - {reason}' if result.winner is not None else f'Draw - {reason}'
        return self.players[self.board.turn].name + ' to move' + (' | Check!' if self.board.check() else '')

    def button(self, rect, label, enabled=True):
        pygame.draw.rect(self.screen, '#79543b' if enabled else '#50483f', rect, border_radius=7)
        text = self.font.render(label, True, IVORY)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def draw(self):
        self.screen.fill('#30251e')
        destinations = {m.to_square for m in self.targets}
        for row in range(8):
            for col in range(8):
                square = chess.square(col, 7-row)
                rect = pygame.Rect(col*SIZE, row*SIZE, SIZE, SIZE)
                pygame.draw.rect(self.screen, BEIGE if (row+col)%2==0 else BROWN, rect)
                if square == self.selected:
                    pygame.draw.rect(self.screen, '#d8bd55', rect)
                p = self.board.piece_at(square)
                if p: p.draw(self.screen, self.piece_font, rect.center)
                if square in destinations:
                    pygame.draw.circle(self.screen, '#657b45', rect.center, 35 if p else 10, 4 if p else 0)
                if col == 0:
                    self.screen.blit(self.small.render(str(8-row), True, CHARCOAL), (3,row*SIZE+2))
                if row == 7:
                    self.screen.blit(self.small.render('abcdefgh'[col], True, CHARCOAL), (col*SIZE+66,623))
        self.screen.blit(self.font.render(self.status(), True, IVORY), (16,653))
        self.screen.blit(self.small.render('Click a piece, then a highlighted square.', True, BEIGE), (16,680))
        self.button(self.undo_button, 'Undo move')
        self.button(self.restart_button, 'Restart')
        self.button(self.draw_button, 'Claim draw', not self.claimed and not self.board.outcome() and self.board.can_claim_draw())
        if self.pending:
            pygame.draw.rect(self.screen, '#30251e', (80,250,480,140), border_radius=10)
            self.screen.blit(self.font.render('Choose promotion: Q / R / B / N', True, IVORY), (100,270))
            for i, kind in enumerate([chess.QUEEN,chess.ROOK,chess.BISHOP,chess.KNIGHT]):
                PIECES[kind](self.board.turn).draw(self.screen,self.piece_font,(140+i*120,340))
        pygame.display.flip()

    def promote(self, kind):
        for move in self.pending:
            if move.promotion == kind:
                self.board.move(move)
                self.clear_selection()
                break

    def click(self, pos):
        x,y = pos
        if self.restart_button.collidepoint(pos):
            self.board.reset(); self.claimed=False; self.clear_selection(); return
        if self.undo_button.collidepoint(pos):
            if not self.claimed: self.board.undo()
            self.claimed=False; self.clear_selection(); return
        if self.claimed or self.board.outcome(): return
        if self.pending:
            if 80 <= x < 560 and 305 <= y < 390:
                self.promote([chess.QUEEN,chess.ROOK,chess.BISHOP,chess.KNIGHT][(x-80)//120])
            return
        if self.draw_button.collidepoint(pos) and self.board.can_claim_draw():
            self.claimed=True; self.clear_selection(); return
        if not (0 <= x < BOARD and 0 <= y < BOARD): return
        square = chess.square(x//SIZE, 7-y//SIZE)
        piece = self.board.piece_at(square)
        if piece and piece.color == self.board.turn:
            if square == self.selected: self.clear_selection()
            else:
                self.selected = square
                self.targets = self.board.moves(square)
            return
        choices = [m for m in self.targets if m.to_square == square]
        if len(choices)>1: self.pending=choices
        elif choices:
            self.board.move(choices[0]); self.clear_selection()
        else: self.clear_selection()

    def run(self):
        running=True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running=False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: self.click(event.pos)
                elif event.type == pygame.KEYDOWN and self.pending:
                    keys={pygame.K_q:chess.QUEEN,pygame.K_r:chess.ROOK,pygame.K_b:chess.BISHOP,pygame.K_n:chess.KNIGHT}
                    if event.key in keys: self.promote(keys[event.key])
                    elif event.key == pygame.K_ESCAPE: self.clear_selection()
            self.draw()
            self.clock.tick(30)
        pygame.quit()

if __name__ == '__main__':
    ChessGame().run()
