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


VESSEL_COLOR = (36, 36, 156)
VESSEL_COLOR_ALT = (81, 81, 173)
VESSEL_COLOR_ALT_2 = (51, 75, 82)
VESSEL_COLOR_WINDOW = (153, 233, 255)

GREY_COLOR = (80, 80, 80)
ORANGE_COLOR = (255, 128, 0)
YELLOW_COLOR = (255, 255, 0)

SECTION_NB = 18

AUDIO_TRIGGER_THRESHOLD = 0.30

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
				return self.current
			if (self.current <= self.start and self.direction < 0) :
				self.current = self.max
				self.trigger = True
				return self.current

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
	global gwidth, gheight, gradius, gcenter
	global colorLFO, degreeOffsetLFO, trajXLFO, trajYLFO, trajZLFO, circleLFO

	gwidth = 1280
	gheight = 720
	gradius = math.sqrt(gwidth * gwidth + gheight * gheight)
	gcenter = (gwidth / 2, gheight / 2)
	colorLFO = LFO(0, 1536, 1, direction=1, type=LFOType.SAW)
	degreeOffsetLFO = LFO(0, 360, 0.5, direction=1, type=LFOType.SAW)

	trajXLFO = LFO(0, gwidth/2, 0.5, type=LFOType.SINE)
	trajYLFO = LFO(0, gheight/2, 1, type=LFOType.SINE)
	trajZLFO = LFO(0.5, 1.5, 0.1, type=LFOType.SINE)

	circleLFO = LFO(0, 1, 0.1, direction=1, type=LFOType.SAW)
	#travelingLoop = LFO(0, gwidth, 1, direction=1,type=LFOType.SAW)


def getAudioInRatio(etc):
	return abs(etc.audio_in[0] / 48000.0)


def draw(screen, etc):
	global gwidth, gheight, gcenter
	global trajXLFO, trajYLFO, trajZLFO

	global mean_audio_ratio

	mean_audio_ratio = getMeanAudioInRatio(etc)

	drawBG(screen, etc)
	updateLFO(etc)

	# vessel_coords = gcenter
	vessel_coords = (gcenter[0]/2+trajXLFO.current, gcenter[1]/2+trajYLFO.current)

	drawVessel(screen, etc, vessel_coords, trajZLFO.current)

def updateLFO(etc):
	global colorLFO, degreeOffsetLFO, trajXLFO, trajYLFO, trajZLFO, circleLFO
	colorLFO.update()
	degreeOffsetLFO.update()
	ratio = getAudioInRatio(etc)
	if circleLFO.current == 0:
		circleLFO.step = 0.1
	if circleLFO.current > 0 or ratio > etc.knob2 * 0.1:
		circleLFO.step = 0.1 + 0.1 * ratio
		circleLFO.update()

	trajXLFO.update()
	trajYLFO.update()
	trajZLFO.update()


def drawBG(screen, etc):
	global gwidth, gheight, radianOffsetLFO

	degree_offset = degreeOffsetLFO.current

	sectionNb = int((etc.knob1 + 1) * SECTION_NB)

	tint = int(etc.knob5 * 255)

	(r,g,b)  = rainbow(colorLFO.current, tint)

	r_rev = 255 - r
	g_rev = 255 - g
	b_rev = 255 - b

	color = pygame.Color(r, g, b)
	rev_color = pygame.Color(r_rev, g_rev, b_rev)

	bg_color = pygame.Color(0, 0, 0)
	circle_color = rev_color

	if mean_audio_ratio > AUDIO_TRIGGER_THRESHOLD:
		circle_color = color
		color = rev_color
		bg_color = (255, 255, 255)

	pygame.draw.rect(screen, bg_color, [0, 0, gwidth, gheight])

	# drawBGSection(screen, 2, sectionNb * 2, rev_color, degree_offset)
	distance1 = int(circleLFO.current*gwidth/2)
	#distance2 = int((gwidth/2 + distance1/4)%(gwidth/2))
	drawBGCircle(screen, circle_color, distance1)
	#drawBGCircle(screen, circle_color, distance2)

	for i in range(0, sectionNb):
		drawBGSection(screen, i * 2, sectionNb * 2, color, degree_offset)


def drawBGCircle(screen, color, distance_from_center):
	global gwidth, gheight, gradius, gcenter

	pygame.draw.circle(screen, color, gcenter, distance_from_center * 2, distance_from_center)


def rainbow(valeur, tint):
	valeur = max(0, min(6*256, valeur))
	tint = max(0, min(256, tint))

	segment = valeur // 256
	reste = valeur % 256
	
	if segment == 0:
		return (255, reste, tint)
	elif segment == 1:
		return (255 - reste, 255, tint)
	elif segment == 2:
		return (tint, 255, reste)
	elif segment == 3:
		return (tint, 255 - reste, 255)
	elif segment == 4:
		return (reste, tint, 255)
	else:
		return (255, tint, 255 - reste)

def getSaucer():
	rect = pygame.Rect((0, 0, 200, 200))
	surface = pygame.Surface(rect.size, pygame.SRCALPHA)

	saucer = (40, 120, 150, 60)
	saucer_window = (100, 100)
	saucer_window_radius = 50

	pygame.draw.ellipse(surface, VESSEL_COLOR, saucer)

	# pygame.draw.circle(surface, VESSEL_COLOR_WINDOW, saucer_window, saucer_window_radius, 0, draw_top_right=True)
	# pygame.draw.circle(surface, VESSEL_COLOR_WINDOW, saucer_window, saucer_window_radius, 0, draw_top_left=True)

	return surface


def getRocket(etc):
	surface = pygame.Surface((200, 350), pygame.SRCALPHA)

	rocket_top_coords = (100, 90)
	rocket_body = [(50, 90), (40, 200), (160, 200), (150, 90), (50, 100)]

	rocket_antenna = [(100, 0), (80, 80), (120, 80), (100, 0)]
	rocket_booster = [(0, 0), (15, 50), (30, 0), (0, 0)]
	rocket_booster_sm = [(10, 0), (15, 27), (20, 0), (0, 0)]

	rocket_spoiler_l = [(45, 0), (45, 25), (35, 30), (20, 35), (5, 50) ,(5, 36), (15, 20), (30, 5)]
	rocket_spoiler_l = shift_coords(rocket_spoiler_l, 0, 160)

	rocket_spoiler_r = [(0, 0), (0, 25), (10, 30), (25, 35), (40, 50) ,(40, 36), (30, 20), (15, 5)]
	rocket_spoiler_r = shift_coords(rocket_spoiler_r, 152, 160)

	booster_surface = pygame.Surface((30, 50), pygame.SRCALPHA)
	pygame.draw.polygon(booster_surface, ORANGE_COLOR, rocket_booster)
	pygame.draw.polygon(booster_surface, YELLOW_COLOR, rocket_booster_sm)

	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (0, 160, 100, 130), math.pi/2, math.pi, 5)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (0, 180, 100, 100), math.pi/2, math.pi, 5)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (1, 160, 100, 130), math.pi/2, math.pi, 4)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (1, 180, 100, 100), math.pi/2, math.pi, 4)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (2, 160, 100, 130), math.pi/2, math.pi, 3)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (2, 180, 100, 100), math.pi/2, math.pi, 3)

	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (100, 160, 100, 130), 0, math.pi/2, 5)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (100, 180, 100, 100), 0, math.pi/2, 5)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (99, 160, 100, 130), 0, math.pi/2, 4)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (99, 180, 100, 100), 0, math.pi/2, 4)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (98, 160, 100, 130), 0, math.pi/2, 3)
	pygame.draw.arc(surface, VESSEL_COLOR_ALT, (98, 180, 100, 100), 0, math.pi/2, 3)

	pygame.draw.polygon(surface, VESSEL_COLOR_ALT, rocket_spoiler_l)
	pygame.draw.polygon(surface, VESSEL_COLOR_ALT, rocket_spoiler_r)

	# booster_coords = shift_coords((100, 195), random.randint(0, 5), random.randint(0, 5))

	pygame.draw.polygon(surface, VESSEL_COLOR_ALT_2, rocket_antenna)
	pygame.draw.circle(surface, VESSEL_COLOR, rocket_top_coords, 50)

	booster_scale = 0.8 + 1.3 * random.random()
	booster_surface = scale_surface(booster_surface, booster_scale)
	booster_coords = center_surface_coords((100, 195), booster_surface, True)
	surface.blit(booster_surface, booster_coords)

	pygame.draw.polygon(surface, VESSEL_COLOR, rocket_body)

	window_col = VESSEL_COLOR_WINDOW

	windows_radius = 18

	global mean_audio_ratio
	if mean_audio_ratio > AUDIO_TRIGGER_THRESHOLD:
		window_col = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
		windows_radius = int(windows_radius * (1 + mean_audio_ratio))

	pygame.draw.circle(surface, window_col, rocket_top_coords, windows_radius)

	return surface


def getVessel1():
	rect = pygame.Rect((0, 0, 200, 300))
	surface = pygame.Surface(rect.size, pygame.SRCALPHA)

	vessel = [(100, 0), (70, 80), (20, 140), (90, 210), (110, 210), (180, 140), (130, 80), (100, 0)]
	vessel_alt = [(100, 80), (80, 140), (100, 180), (120, 140), (100, 80)]
	vessel_window = [(90, 20), (80, 40), (120, 40), (110, 20), (90, 20)]

	reactor = (100, 200)

	pygame.draw.polygon(surface, VESSEL_COLOR, vessel)
	pygame.draw.polygon(surface, VESSEL_COLOR_ALT, vessel_alt)
	pygame.draw.polygon(surface, VESSEL_COLOR_WINDOW, vessel_window)
	
	pygame.draw.circle(surface, GREY_COLOR, reactor, 16)

	l1 = getRandomLineCoord([95, 200, 85, 250])
	l2 = getRandomLineCoord([99, 200, 95, 250])
	l3 = getRandomLineCoord([102, 200, 105, 250])
	l4 = getRandomLineCoord([105, 200, 115, 250])

	pygame.draw.line(surface, ORANGE_COLOR, l1[0], l1[1], 5)
	pygame.draw.line(surface, ORANGE_COLOR, l2[0], l2[1], 5)
	pygame.draw.line(surface, ORANGE_COLOR, l3[0], l3[1], 5)
	pygame.draw.line(surface, ORANGE_COLOR, l4[0], l4[1], 5)
	pygame.draw.line(surface, ORANGE_COLOR, l4[0], l4[1], 5)

	return surface


def drawVessel(screen, etc, coords, scale):
	global gwidth, gheight, trajZLFO

	surface = getRocket(etc)
	drawSurface(screen, surface, coords, scale, True, True)

	surface = getVessel1()
	drawSurface(screen, surface, (gwidth-coords[0], gheight-coords[1]), trajZLFO.max - scale, True, True)


def scale_surface(surface, scale):
	scaled_target = scale_array((surface.get_width(), surface.get_height()), scale)
	scaled_surface = pygame.transform.scale(surface, scaled_target)
	return scaled_surface

def center_surface_coords(coords, suface, center_x=False, center_y=False):
	return shift_coords(coords, -suface.get_width()/2 if center_x else 0, -suface.get_height()/2 if center_y else 0)


def drawSurface(screen, surface, coords, scale=0, center_x=False, center_y=False):
	scaled_surface = scale_surface(surface, scale)
	coords = center_surface_coords(coords, scaled_surface, center_x, center_y)
	screen.blit(scaled_surface, coords)


def getMeanAudioInRatio(etc):
	return abs(sum([abs(number) for number in etc.audio_in]) / len(etc.audio_in) / 48000.0)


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


def scale_array(arr, scale):
	new_arr = []
	if isinstance(arr, tuple):
		return tuple(scale_array([v for v in arr], scale))
	for val in arr:
		if isinstance(val, tuple):
			new_arr.append(tuple([int(v * scale) for v in val]))
		else:
			new_arr.append(int(val * scale))
	return new_arr


def getRandomLineCoord(coords):
	src_random_range = 1
	trg_random_range = 9

	return (random.randint(coords[0]-src_random_range, coords[0]+src_random_range), random.randint(coords[1]-src_random_range, coords[1]+src_random_range)), (random.randint(coords[2]-trg_random_range, coords[2]+trg_random_range), random.randint(coords[3]-trg_random_range, coords[3]+trg_random_range))


def drawBGSection(screen, section_index, num_sections, color, degree_offset):
	global gwidth, gheight, gradius, gcenter

	angle_offset = math.radians(degree_offset)

	start_angle = (2 * math.pi / num_sections) * section_index + angle_offset
	end_angle = (2 * math.pi / num_sections) * (section_index + 1) + angle_offset

	vertex1 = gcenter

	x2 = gcenter[0] + gradius * math.cos(start_angle)
	y2 = gcenter[1] + gradius * math.sin(start_angle)
	vertex2 = (x2, y2)

	x3 = gcenter[0] + gradius * math.cos(end_angle)
	y3 = gcenter[1] + gradius * math.sin(end_angle)
	vertex3 = (x3, y3)

	pygame.draw.polygon(screen, color, [vertex1, vertex2, vertex3])

