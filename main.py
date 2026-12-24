import asyncio
import pygame
import random
import math

W, H = 1280, 720

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("NEON CITY — GTA Prototype")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 20, bold=True)
    big_font = pygame.font.SysFont("Arial", 42, bold=True)

    # ---------- КАРТА ----------
    WORLD_W, WORLD_H = 4000, 4000
    BLOCK = 400
    ROAD = 100

    buildings, roads = [], []
    for gx in range(0, WORLD_W, BLOCK):
        for gy in range(0, WORLD_H, BLOCK):
            roads.append(pygame.Rect(gx, gy, BLOCK, ROAD))
            roads.append(pygame.Rect(gx, gy, ROAD, BLOCK))
            for _ in range(random.randint(1, 3)):
                bw = random.randint(120, 220)
                bh = random.randint(120, 220)
                bx = gx + ROAD + random.randint(10, max(11, BLOCK - ROAD - bw - 10))
                by = gy + ROAD + random.randint(10, max(11, BLOCK - ROAD - bh - 10))
                color = random.choice([(60,60,80),(80,70,90),(50,80,90),(90,60,70)])
                buildings.append((pygame.Rect(bx, by, bw, bh), color))

    def is_on_road(x, y):
        for r in roads:
            if r.collidepoint(x, y):
                return True
        return False

    def blocked(rect):
        for b, _ in buildings:
            if rect.colliderect(b):
                return True
        return False

    class Player:
        def __init__(self):
            self.x, self.y = 250, 250
            self.angle = 0
            self.speed = 0
            self.hp = 100
            self.money = 500
            self.wanted = 0
            self.in_car = None
            self.color = (80, 200, 255)

        def update(self, dt, keys):
            if self.in_car: return
            accel = 0
            if keys[pygame.K_w]: accel = 600
            if keys[pygame.K_s]: accel = -400
            if accel == 0: self.speed *= 0.85
            else: self.speed += accel * dt
            self.speed = max(-150, min(300, self.speed))
            turn = 0
            if keys[pygame.K_a]: turn = -3
            if keys[pygame.K_d]: turn = 3
            if abs(self.speed) > 20:
                self.angle += turn * dt * (self.speed / 200) * 60
            rad = math.radians(self.angle)
            nx = self.x + math.cos(rad) * self.speed * dt
            ny = self.y + math.sin(rad) * self.speed * dt
            rect = pygame.Rect(nx-15, ny-15, 30, 30)
            if 0 < nx < WORLD_W and 0 < ny < WORLD_H and not blocked(rect):
                self.x, self.y = nx, ny

        def draw(self, cam):
            rect = pygame.Rect(self.x-15-cam[0], self.y-15-cam[1], 30, 30)
            pygame.draw.rect(screen, self.color, rect, border_radius=6)
            rad = math.radians(self.angle)
            p1 = (self.x-cam[0], self.y-cam[1])
            p2 = (self.x+math.cos(rad)*25-cam[0], self.y+math.sin(rad)*25-cam[1])
            pygame.draw.line(screen, (255,255,255), p1, p2, 4)

    class Car:
        def __init__(self, x, y, angle=0, color=None):
            self.x, self.y = x, y
            self.angle = angle
            self.speed = 0
            self.color = color or random.choice([(200,50,50),(50,150,220),(220,180,50),(80,200,80),(200,200,200)])
            self.driver = None

        def update(self, dt):
            if self.driver == "npc":
                self.speed = 150
                if random.random() < 0.005:
                    self.angle = (self.angle // 90) * 90 + random.choice([0,90,180,270])
            rad = math.radians(self.angle)
            nx = self.x + math.cos(rad) * self.speed * dt
            ny = self.y + math.sin(rad) * self.speed * dt
            rect = pygame.Rect(nx-30, ny-15, 60, 30)
            if 0 < nx < WORLD_W and 0 < ny < WORLD_H and not blocked(rect):
                self.x, self.y = nx, ny
            else:
                self.speed = 0

        def draw(self, cam):
            cx, cy = self.x - cam[0], self.y - cam[1]
            if not (-100 < cx < W+100 and -100 < cy < H+100): return
            surf = pygame.Surface((60, 30), pygame.SRCALPHA)
            pygame.draw.rect(surf, self.color, (0,0,60,30), border_radius=6)
            pygame.draw.rect(surf, (30,30,40), (10,5,40,20), border_radius=3)
            rot = pygame.transform.rotate(surf, -self.angle)
            rect = rot.get_rect(center=(cx, cy))
            screen.blit(rot, rect)

    class Ped:
        def __init__(self, x, y):
            self.x, self.y = x, y
            self.angle = random.uniform(0, 2*math.pi)
            self.speed = random.randint(40, 80)
            self.color = (random.randint(150,255), random.randint(100,200), random.randint(100,200))

        def update(self, dt, player):
            if player.wanted >= 1:
                d = math.hypot(self.x-player.x, self.y-player.y)
                if d < 200:
                    self.angle = math.atan2(self.y-player.y, self.x-player.x)
                    self.speed = 120
            self.x += math.cos(self.angle) * self.speed * dt
            self.y += math.sin(self.angle) * self.speed * dt
            rect = pygame.Rect(self.x-8, self.y-8, 16, 16)
            if blocked(rect) or not (0 < self.x < WORLD_W and 0 < self.y < WORLD_H):
                self.angle += math.pi

        def draw(self, cam):
            cx, cy = self.x - cam[0], self.y - cam[1]
            if -50 < cx < W+50 and -50 < cy < H+50:
                pygame.draw.circle(screen, self.color, (int(cx), int(cy)), 8)

    class Cop:
        def __init__(self, x, y):
            self.x, self.y = x, y
            self.angle = 0
            self.speed = 180

        def update(self, dt, player):
            d = math.hypot(self.x-player.x, self.y-player.y)
            if d > 30:
                self.angle = math.atan2(player.y-self.y, player.x-self.x)
                self.x += math.cos(self.angle)*self.speed*dt
                self.y += math.sin(self.angle)*self.speed*dt
            else:
                player.hp -= 30*dt
                if player.hp <= 0:
                    player.hp = 100
                    player.wanted = 0
                    player.x, player.y = 250, 250
                    player.money = max(0, player.money - 200)

        def draw(self, cam):
            cx, cy = self.x - cam[0], self.y - cam[1]
            if -50 < cx < W+50 and -50 < cy < H+50:
                pygame.draw.circle(screen, (30,60,220), (int(cx), int(cy)), 10)
                pygame.draw.circle(screen, (255,255,255), (int(cx), int(cy)), 4)

    missions = [
        {"pos": (800, 800), "reward": 500, "name": "Доставка посылки"},
        {"pos": (1600, 1200), "reward": 800, "name": "Угнать тачку"},
        {"pos": (2000, 2200), "reward": 1200, "name": "Побег от копов"},
    ]

    player = Player()
    cars = [Car(random.randint(100, WORLD_W-100), random.randint(100, WORLD_H-100),
                random.choice([0,90,180,270]), color=(220,60,60)) for _ in range(2)]
    for _ in range(30):
        x = random.randint(100, WORLD_W-100)
        y = random.randint(100, WORLD_H-100)
        if is_on_road(x, y):
            cars.append(Car(x, y, random.choice([0,90,180,270])))

    peds = [Ped(random.randint(100, WORLD_W-100), random.randint(100, WORLD_H-100)) for _ in range(120)]
    cops = []
    current_mission = 0
    msg = ""
    msg_timer = 0

    def show_msg(text, duration=2.0):
        nonlocal msg, msg_timer
        msg = text
        msg_timer = duration

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        keys = pygame.key.get_pressed()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            if e.type == pygame.KEYDOWN and e.key == pygame.K_e:
                if player.in_car:
                    car = player.in_car
                    car.driver = None
                    player.in_car = None
                    player.x, player.y = car.x, car.y
                else:
                    for c in cars:
                        if math.hypot(c.x-player.x, c.y-player.y) < 80:
                            player.in_car = c
                            c.driver = "player"
                            player.wanted = min(5, player.wanted + 1)
                            show_msg("УГОН! Розыск +1")
                            if len(cops) < 5:
                                cops.append(Cop(c.x+200, c.y+200))
                            break
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                for p in peds:
                    if math.hypot(p.x-player.x, p.y-player.y) < 100:
                        peds.remove(p)
                        player.money += 50
                        player.wanted = min(5, player.wanted + 1)
                        show_msg("+50$ | Розыск +1")
                        if len(cops) < 5:
                            cops.append(Cop(player.x+200, player.y+200))
                        break

        if player.in_car:
            car = player.in_car
            accel = 0
            if keys[pygame.K_w]: accel = 500
            if keys[pygame.K_s]: accel = -300
            if accel: car.speed += accel*dt
            else: car.speed *= 0.92
            car.speed = max(-200, min(350, car.speed))
            turn = 0
            if keys[pygame.K_a]: turn = -2.5
            if keys[pygame.K_d]: turn = 2.5
            if abs(car.speed) > 20:
                car.angle += turn * dt * (car.speed/200) * 60
            rad = math.radians(car.angle)
            nx = car.x + math.cos(rad)*car.speed*dt
            ny = car.y + math.sin(rad)*car.speed*dt
            rect = pygame.Rect(nx-30, ny-15, 60, 30)
            if 0 < nx < WORLD_W and 0 < ny < WORLD_H and not blocked(rect):
                car.x, car.y = nx, ny
            else:
                car.speed = 0
            player.x, player.y = car.x, car.y
            player.angle = car.angle
        else:
            player.update(dt, keys)

        for c in cars:
            if c.driver != "player": c.update(dt)
        for p in peds: p.update(dt, player)
        for c in cops: c.update(dt, player)

        m = missions[current_mission]
        if math.hypot(player.x-m["pos"][0], player.y-m["pos"][1]) < 60:
            player.money += m["reward"]
            show_msg(f"{m['name']} +{m['reward']}$")
            current_mission = (current_mission + 1) % len(missions)

        if player.wanted > 0 and random.random() < 0.0005:
            player.wanted -= 1
        if player.wanted == 0:
            cops.clear()

        cam_x = player.x - W//2
        cam_y = player.y - H//2
        cam = (cam_x, cam_y)
        screen.fill((40, 120, 60))

        for r in roads:
            rr = r.move(-cam_x, -cam_y)
            if -BLOCK < rr.x < W+BLOCK and -BLOCK < rr.y < H+BLOCK:
                pygame.draw.rect(screen, (60,60,65), rr)

        for b, col in buildings:
            br = b.move(-cam_x, -cam_y)
            if -300 < br.x < W+300 and -300 < br.y < H+300:
                pygame.draw.rect(screen, col, br)
                pygame.draw.rect(screen, (20,20,30), br, 2)

        mx, my = m["pos"][0]-cam_x, m["pos"][1]-cam_y
        if -50 < mx < W+50 and -50 < my < H+50:
            pygame.draw.circle(screen, (255,220,0), (int(mx), int(my)), 25, 4)
            pygame.draw.circle(screen, (255,220,0), (int(mx), int(my)), 8)

        for p in peds: p.draw(cam)
        for c in cars: c.draw(cam)
        for c in cops: c.draw(cam)
        player.draw(cam)

        pygame.draw.rect(screen, (80,0,0), (20, 20, 200, 20))
        pygame.draw.rect(screen, (220,40,40), (20, 20, 200*player.hp/100, 20))
        screen.blit(font.render("HP", True, (255,255,255)), (230, 20))
        screen.blit(font.render(f"${player.money}", True, (255,255,0)), (20, 50))
        for i in range(player.wanted):
            screen.blit(big_font.render("*", True, (255,50,50)), (W-60-i*40, 10))
        screen.blit(font.render(f"Миссия: {m['name']} — ${m['reward']}", True, (255,255,255)), (W-400, 60))
        screen.blit(font.render("WASD — движение | E — машина | SPACE — ограбить", True, (200,200,200)), (20, H-30))

        mm_size = 150
        mm_x, mm_y = W-mm_size-20, H-mm_size-20
        pygame.draw.rect(screen, (0,0,0), (mm_x, mm_y, mm_size, mm_size))
        pygame.draw.rect(screen, (255,255,255), (mm_x, mm_y, mm_size, mm_size), 2)
        scale = mm_size / WORLD_W
        for b, _ in buildings:
            pygame.draw.rect(screen, (90,90,90),
                (mm_x + b.x*scale, mm_y + b.y*scale, max(1,b.w*scale), max(1,b.h*scale)))
        pygame.draw.circle(screen, (255,220,0),
            (int(mm_x + m["pos"][0]*scale), int(mm_y + m["pos"][1]*scale)), 3)
        for c in cops:
            pygame.draw.circle(screen, (50,100,255),
                (int(mm_x + c.x*scale), int(mm_y + c.y*scale)), 2)
        pygame.draw.circle(screen, (0,255,255),
            (int(mm_x + player.x*scale), int(mm_y + player.y*scale)), 4)

        if msg_timer > 0:
            text = big_font.render(msg, True, (255,255,100))
            screen.blit(text, (W//2 - text.get_width()//2, 100))
            msg_timer -= dt

        pygame.display.flip()
        await asyncio.sleep(0)   # ⚠️ обязательно для браузера

    pygame.quit()

asyncio.run(main())
