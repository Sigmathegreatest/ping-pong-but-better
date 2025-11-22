import pygame
import socket
import threading
import json
import sys

WIDTH, HEIGHT = 800, 600

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pong Online")
clock = pygame.time.Clock()

# великий шрифт ×3
font_big = pygame.font.SysFont("Arial", 120, bold=True)
font_mid = pygame.font.SysFont("Arial", 48, bold=True)

my_id = None
server_state = {}
lock = threading.Lock()

def draw_text_with_outline(text, font, color, outline_color, x, y, center=True):
    """Рендер тексту з чорним контуром."""
    base = font.render(text, True, color)
    outline = font.render(text, True, outline_color)

    offsets = [(-2,0), (2,0), (0,-2), (0,2)]
    for dx, dy in offsets:
        screen.blit(outline, (x + dx, y + dy))

    if center:
        rect = base.get_rect(center=(x, y))
        screen.blit(base, rect)
    else:
        screen.blit(base, (x, y))


def listen_server(sock):
    global server_state, my_id

    buffer = ""
    while True:
        try:
            data = sock.recv(4096).decode()
            if not data:
                continue

            buffer += data
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)

                if my_id is None:
                    my_id = int(line)
                    print("My ID =", my_id)
                    continue

                try:
                    state = json.loads(line)
                except:
                    continue

                with lock:
                    server_state = state

        except Exception as e:
            print("Connection lost:", e)
            return


def main():
    host = "localhost"
    port = 8080

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, port))

    threading.Thread(target=listen_server, args=(sock,), daemon=True).start()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sock.close()
                pygame.quit()
                sys.exit()

        # --- Надсилаємо позицію миші ---
        mx, my = pygame.mouse.get_pos()
        try:
            sock.sendall(f"POS:{my}\n".encode())
        except:
            pass

        screen.fill((0, 0, 0))

        with lock:
            if not server_state:
                pygame.display.flip()
                clock.tick(60)
                continue

            paddles = server_state["paddles"]
            ball = server_state["ball"]
            scores = server_state["scores"]
            winner = server_state["winner"]
            countdown = server_state["countdown"]

        # --- Малюємо зону ---
        pygame.draw.rect(screen, (255, 255, 255), (0, 50, WIDTH, 550), 2)

        # Платформи
        pygame.draw.rect(screen, (255, 255, 255), (20, paddles["0"], 20, 100))
        pygame.draw.rect(screen, (255, 255, 255), (WIDTH - 40, paddles["1"], 20, 100))

        # М’яч
        pygame.draw.circle(screen, (255, 255, 255), (ball["x"], ball["y"]), 10)

        # --- Рахунок з великими цифрами та обводкою ---
        # Лівий
        draw_text_with_outline(
            str(scores[0]),
            font_big,
            (255, 255, 255),
            (0, 0, 0),
            WIDTH // 4,
            100
        )

        # Правий
        draw_text_with_outline(
            str(scores[1]),
            font_big,
            (255, 255, 255),
            (0, 0, 0),
            WIDTH * 3 // 4,
            100
        )

        # --- Куточки (рамки) для рахунку ---
        def draw_corner(x, y, size=80, thickness=6):
            # горизонтальна
            pygame.draw.line(screen, (255,255,255), (x, y), (x + size, y), thickness)
            # вертикальна
            pygame.draw.line(screen, (255,255,255), (x, y), (x, y + size), thickness)

        # Лівий куточок
        draw_corner(40, 40)
        # Правий куточок
        draw_corner(WIDTH - 40 - 80, 40)

        # --- Countdown ---
        if countdown > 0:
            draw_text_with_outline(
                str(countdown),
                font_big,
                (255, 255, 0),
                (0,0,0),
                WIDTH // 2,
                HEIGHT // 2
            )

        # --- Кінець гри (але НЕ виходимо та не закриваємо сокет) ---
        if winner is not None:
            draw_text_with_outline(
                f"WINNER: PLAYER {winner}",
                font_mid,
                (255, 200, 0),
                (0,0,0),
                WIDTH // 2,
                HEIGHT // 2 + 150
            )

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
