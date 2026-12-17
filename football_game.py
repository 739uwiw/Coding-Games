import pygame
import sys
import math
import cv2
import numpy as np

# Initialize Pygame & Joystick
pygame.init()
pygame.joystick.init()

# 1080p-friendly 16:9 YouTube Resolution (1280x720 HD)
WIDTH, HEIGHT = 1280, 720
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Python FC - Recording Mode")

# Setup OpenCV Video Writer for YouTube (MP4)
OUTPUT_FILE = "youtube_gameplay.mp4"
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
video_writer = cv2.VideoWriter(OUTPUT_FILE, fourcc, FPS, (WIDTH, HEIGHT))

# Colors
PITCH_LIGHT = (46, 160, 67)
PITCH_DARK = (38, 140, 58)
LINE_COLOR = (230, 240, 230)
P1_COLOR = (0, 120, 255)
AI_COLOR = (255, 59, 48)
BALL_COLOR = (255, 255, 255)
SHADOW_COLOR = (20, 80, 30)
HUD_BG = (15, 23, 42, 210)

font_small = pygame.font.SysFont("Segoe UI", 20, bold=True)

# Detect Controller
joystick = None
if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()

# Entities
PLAYER_RADIUS = 22
BALL_RADIUS = 12
GOAL_WIDTH = 30
GOAL_HEIGHT = 200

p1_pos = [320.0, HEIGHT / 2]
ai_pos = [WIDTH - 320.0, HEIGHT / 2]
ball_pos = [WIDTH / 2, HEIGHT / 2]
ball_vel = [0.0, 0.0]

BASE_SPEED = 5.5
SPRINT_SPEED = 8.5
AI_SPEED = 5.0
FRICTION = 0.985

score_p1 = 0
score_ai = 0
clock = pygame.time.Clock()
frame_count = 0


def reset_positions():
    global p1_pos, ai_pos, ball_pos, ball_vel
    p1_pos = [320.0, HEIGHT / 2]
    ai_pos = [WIDTH - 320.0, HEIGHT / 2]
    ball_pos = [WIDTH / 2, HEIGHT / 2]
    ball_vel = [0.0, 0.0]


def draw_pitch():
    screen.fill(PITCH_LIGHT)
    stripe_w = WIDTH // 12
    for i in range(12):
        if i % 2 == 0:
            pygame.draw.rect(screen, PITCH_DARK, (i * stripe_w, 0, stripe_w, HEIGHT))

    margin = 35
    pygame.draw.rect(screen, LINE_COLOR, (margin, margin, WIDTH - margin * 2, HEIGHT - margin * 2), 3)
    pygame.draw.line(screen, LINE_COLOR, (WIDTH // 2, margin), (WIDTH // 2, HEIGHT - margin), 3)
    pygame.draw.circle(screen, LINE_COLOR, (WIDTH // 2, HEIGHT // 2), 90, 3)

    box_w, box_h = 150, 340
    pygame.draw.rect(screen, LINE_COLOR, (margin, (HEIGHT - box_h) // 2, box_w, box_h), 3)
    pygame.draw.rect(screen, LINE_COLOR, (WIDTH - margin - box_w, (HEIGHT - box_h) // 2, box_w, box_h), 3)

    goal_y = (HEIGHT - GOAL_HEIGHT) // 2
    pygame.draw.rect(screen, (255, 255, 255), (5, goal_y, GOAL_WIDTH, GOAL_HEIGHT))
    pygame.draw.rect(screen, (255, 255, 255), (WIDTH - GOAL_WIDTH - 5, goal_y, GOAL_WIDTH, GOAL_HEIGHT))


def draw_hud():
    # Scoreboard
    hud_surface = pygame.Surface((280, 60), pygame.SRCALPHA)
    pygame.draw.rect(hud_surface, HUD_BG, (0, 0, 280, 60), border_radius=15)
    screen.blit(hud_surface, (WIDTH // 2 - 140, 18))

    score_str = f"YOU  {score_p1}  -  {score_ai}  CPU"
    text = font_small.render(score_str, True, (255, 255, 255))
    screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 35))

    # Blinking REC indicator in top-left corner
    if (frame_count // 30) % 2 == 0:
        pygame.draw.circle(screen, (255, 40, 40), (60, 48), 8)
    rec_text = font_small.render("REC 720p60", True, (255, 255, 255))
    screen.blit(rec_text, (78, 35))


def handle_ball_physics(entity_pos, kick_force):
    dx = ball_pos[0] - entity_pos[0]
    dy = ball_pos[1] - entity_pos[1]
    dist = math.hypot(dx, dy)

    if dist < PLAYER_RADIUS + BALL_RADIUS:
        if dist == 0:
            dist = 1
        nx, ny = dx / dist, dy / dist
        overlap = (PLAYER_RADIUS + BALL_RADIUS) - dist
        ball_pos[0] += nx * overlap
        ball_pos[1] += ny * overlap
        ball_vel[0] = nx * kick_force
        ball_vel[1] = ny * kick_force


running = True
while running:
    shoot_triggered = False
    sprinting = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.JOYBUTTONDOWN and event.button in (0, 1):
            shoot_triggered = True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            shoot_triggered = True

    # Controller or Mouse Controls
    if joystick:
        axis_x, axis_y = joystick.get_axis(0), joystick.get_axis(1)
        if joystick.get_numaxes() > 5 and joystick.get_axis(5) > 0.2:
            sprinting = True
        if abs(axis_x) > 0.15 or abs(axis_y) > 0.15:
            speed = SPRINT_SPEED if sprinting else BASE_SPEED
            p1_pos[0] += axis_x * speed
            p1_pos[1] += axis_y * speed
    else:
        if pygame.mouse.get_pressed()[2]:
            sprinting = True
        mx, my = pygame.mouse.get_pos()
        dx, dy = mx - p1_pos[0], my - p1_pos[1]
        dist = math.hypot(dx, dy)
        if dist > 5:
            speed = SPRINT_SPEED if sprinting else BASE_SPEED
            p1_pos[0] += (dx / dist) * min(speed, dist)
            p1_pos[1] += (dy / dist) * min(speed, dist)

    p1_pos[0] = max(35 + PLAYER_RADIUS, min(WIDTH - 35 - PLAYER_RADIUS, p1_pos[0]))
    p1_pos[1] = max(35 + PLAYER_RADIUS, min(HEIGHT - 35 - PLAYER_RADIUS, p1_pos[1]))

    # AI Movement
    ai_dx, ai_dy = ball_pos[0] - ai_pos[0], ball_pos[1] - ai_pos[1]
    ai_dist = math.hypot(ai_dx, ai_dy)
    if ai_dist > 0:
        ai_pos[0] += (ai_dx / ai_dist) * AI_SPEED
        ai_pos[1] += (ai_dy / ai_dist) * AI_SPEED

    # Ball Physics
    ball_pos[0] += ball_vel[0]
    ball_pos[1] += ball_vel[1]
    ball_vel[0] *= FRICTION
    ball_vel[1] *= FRICTION

    dist_to_ball = math.hypot(ball_pos[0] - p1_pos[0], ball_pos[1] - p1_pos[1])
    kick_power = 17.0 if (shoot_triggered and dist_to_ball < PLAYER_RADIUS + BALL_RADIUS + 25) else (9.0 if sprinting else 7.0)

    handle_ball_physics(p1_pos, kick_power)
    handle_ball_physics(ai_pos, 8.5)

    # Goals
    goal_top = (HEIGHT - GOAL_HEIGHT) // 2
    goal_bottom = goal_top + GOAL_HEIGHT
    if ball_pos[0] - BALL_RADIUS <= 35 and goal_top < ball_pos[1] < goal_bottom:
        score_ai += 1
        reset_positions()
    elif ball_pos[0] + BALL_RADIUS >= WIDTH - 35 and goal_top < ball_pos[1] < goal_bottom:
        score_p1 += 1
        reset_positions()

    # Wall Bounces
    if ball_pos[0] - BALL_RADIUS < 35:
        ball_pos[0] = 35 + BALL_RADIUS
        ball_vel[0] *= -0.8
    elif ball_pos[0] + BALL_RADIUS > WIDTH - 35:
        ball_pos[0] = WIDTH - 35 - BALL_RADIUS
        ball_vel[0] *= -0.8
    if ball_pos[1] - BALL_RADIUS < 35:
        ball_pos[1] = 35 + BALL_RADIUS
        ball_vel[1] *= -0.8
    elif ball_pos[1] + BALL_RADIUS > HEIGHT - 35:
        ball_pos[1] = HEIGHT - 35 - BALL_RADIUS
        ball_vel[1] *= -0.8

    # Render Frame
    draw_pitch()
    pygame.draw.circle(screen, SHADOW_COLOR, (int(p1_pos[0] + 4), int(p1_pos[1] + 6)), PLAYER_RADIUS)
    pygame.draw.circle(screen, SHADOW_COLOR, (int(ai_pos[0] + 4), int(ai_pos[1] + 6)), PLAYER_RADIUS)
    pygame.draw.circle(screen, SHADOW_COLOR, (int(ball_pos[0] + 3), int(ball_pos[1] + 5)), BALL_RADIUS)

    pygame.draw.circle(screen, P1_COLOR, (int(p1_pos[0]), int(p1_pos[1])), PLAYER_RADIUS)
    pygame.draw.circle(screen, (255, 255, 255), (int(p1_pos[0]), int(p1_pos[1])), PLAYER_RADIUS, 2)
    pygame.draw.circle(screen, AI_COLOR, (int(ai_pos[0]), int(ai_pos[1])), PLAYER_RADIUS)
    pygame.draw.circle(screen, (255, 255, 255), (int(ai_pos[0]), int(ai_pos[1])), PLAYER_RADIUS, 2)
    pygame.draw.circle(screen, BALL_COLOR, (int(ball_pos[0]), int(ball_pos[1])), BALL_RADIUS)

    draw_hud()
    pygame.display.flip()

    # Capture Frame for YouTube Video
    frame_data = pygame.surfarray.array3d(screen)
    frame_data = np.transpose(frame_data, (1, 0, 2))  # Swap X and Y axes
    frame_bgr = cv2.cvtColor(frame_data, cv2.COLOR_RGB2BGR)
    video_writer.write(frame_bgr)

    frame_count += 1
    clock.tick(FPS)

# Save & Finalize Video
video_writer.release()
pygame.quit()
print(f"Saved YouTube video successfully: {OUTPUT_FILE}")
sys.exit()
