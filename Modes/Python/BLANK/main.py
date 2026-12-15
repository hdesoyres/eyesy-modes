import os
import pygame
import math
import time
import random
from enum import Enum


# kill -9 $(ps -ef | grep emulator | head -1 | awk -F ' ' '{print $2}')

class LFOType(Enum):
    SAW = 0
    SINE = 1
    TRIANGLE = 2
    BOOLEAN = 3

class LFO:
    def __init__(self, start, max, step, current = 0, direction = 1, type=LFOType.TRIANGLE, params={}):
        self.start = start
        self.max = max
        self.step = step
        self.current = current
        self.direction = direction
        self.type = type
        self.params = params
        self.trigger = False

    def update(self):
        self.trigger = False
        if (LFOType.SAW == self.type):
            if (self.current >= self.max and self.direction > 0) :
                self.current = self.start
                self.trigger = True
            if (self.current <= self.start and self.direction < 0) :
                self.current = self.max
                self.trigger = True

        elif (LFOType.TRIANGLE == self.type or LFOType.BOOLEAN == self.type or LFOType.SINE == self.type):
            # when it gets to the top, flip direction
            if (self.current >= self.max) :
                self.direction = -1
                self.current = self.max  # in case it steps above max
                self.trigger = True

            # when it gets to the bottom, flip direction
            if (self.current <= self.start) :
                self.direction = 1
                self.current = self.start  # in case it steps below min
                self.trigger = True
            if (LFOType.BOOLEAN == self.type):
                self.value = round(self.current)

        if (LFOType.SINE == self.type):
            amp = (self.max - self.start)
            old_angle = math.asin((self.current - self.start) / amp)
            new_angle = old_angle + math.radians(self.step * self.direction)
            self.current = amp * math.sin(new_angle) + self.start
        else:
            self.current += self.step * self.direction

        return self.current

    def getAdvancement(self):
        adv = (self.current - self.start)/(self.max-self.start)
        if (self.direction > 0):
            return adv
        else:
            return 1 - adv


def setup(screen, etc):
    global gwidth, gheight, gradius, gcenter, coord

    gwidth = 1280
    gheight = 720
    gradius = math.sqrt(gwidth * gwidth + gheight * gheight)
    gcenter = (gwidth / 2, gheight / 2)
    coord = [gwidth/2, gheight/2]



def draw(screen, etc):
    global gwidth, gheight, gcenter, coord

    drawBackground(screen, etc)
#    pygame.K_UP, pygame.K_DOWN, pygame.K_RIGHT, pygame.K_LEFT

    speed = 2

    if etc.input[pygame.K_UP]:
        coord[1] = coord[1] - speed
    if etc.input[pygame.K_DOWN]:
        coord[1] = coord[1] + speed
    if etc.input[pygame.K_RIGHT]:
        coord[0] = coord[0] + speed
    if etc.input[pygame.K_LEFT]:
        coord[0] = coord[0] - speed

    drawAstro(screen, coord)


def drawBackground(screen, etc):
    global gwidth, gheight

    marsgBgImage = pygame.image.load("assets/MARS_BG.png")
    imagerect = marsgBgImage.get_rect()

    screen.fill(pygame.Color(0, 0, 0))
    sacledImage = pygame.transform.scale(marsgBgImage, [gwidth, gheight])

    screen.blit(sacledImage, imagerect)


def shift_coords(coords, shift_x, shift_y):
    new_coords = []
    if isinstance(coords, tuple):
        return tuple(shift_coords([v for v in coords], shift_x, shift_y))
    for val in coords:
        if isinstance(val, tuple):
            new_coords.append(([int(val[0] + shift_x), val[1] + shift_y]))
        else:
            new_coords.append(int(val + shift_x))
    return new_coords


def drawAstro(screen, coord):
    global gwidth, gheight

    astroImage = pygame.image.load("assets/ASTRO.png")

    imagerect = astroImage.get_rect()
    imagerect = shiftRect(imagerect, coord[0], coord[1])
    screen.blit(astroImage, imagerect)


def shiftRect(rect, shift_x, shift_y):
    return pygame.Rect(rect.left + shift_x, rect.top + shift_y, rect.width, rect.height)





