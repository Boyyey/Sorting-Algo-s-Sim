import pygame
import random
import time
import sys
import math
import array
from enum import Enum
from pygame import mixer

# Initialize Pygame and sound
pygame.init()
pygame.font.init()
mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800  # Increased height to fit controls
BAR_WIDTH = 5
MIN_BAR_HEIGHT = 10
MAX_BAR_HEIGHT = 500  # Reduced to fit controls
MARGIN = 2
TOP_MARGIN = 150  # Increased top margin for controls
BOTTOM_MARGIN = 80  # Increased bottom margin for stats
SIDE_MARGIN = 50
CONTROL_PANEL_HEIGHT = 140  # Height of the control panel at the top
FULLSCREEN = False
SOUND_ENABLED = True
SOUND_FREQ_MIN = 100
SOUND_FREQ_MAX = 2000

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BACKGROUND = (18, 18, 29)
BAR_COLOR = (100, 180, 255)
COMPARE_COLOR = (255, 99, 71)
SORTED_COLOR = (76, 187, 23)
PIVOT_COLOR = (238, 130, 238)
BUTTON_COLOR = (50, 60, 80)
BUTTON_HOVER = (70, 90, 110)
BUTTON_TEXT = (220, 220, 220)
TEXT_COLOR = (200, 200, 200)

# Fonts
FONT_SMALL = pygame.font.SysFont('Arial', 14)
FONT_MEDIUM = pygame.font.SysFont('Arial', 16, bold=True)
FONT_LARGE = pygame.font.SysFont('Arial', 24, bold=True)

class Algorithm(Enum):
    BUBBLE_SORT = "Bubble Sort"
    SELECTION_SORT = "Selection Sort"
    INSERTION_SORT = "Insertion Sort"
    MERGE_SORT = "Merge Sort"
    QUICK_SORT = "Quick Sort"
    HEAP_SORT = "Heap Sort"

class Button:
    def __init__(self, x, y, width, height, text, action=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.is_hovered = False
        self.radius = 8
        
    def draw(self, surface):
        color = BUTTON_HOVER if self.is_hovered else BUTTON_COLOR
        # Draw rounded rectangle
        pygame.draw.rect(surface, color, self.rect, border_radius=self.radius)
        pygame.draw.rect(surface, (100, 100, 120), self.rect, 2, border_radius=self.radius)
        
        # Draw text
        text_surface = FONT_MEDIUM.render(self.text, True, BUTTON_TEXT)
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)
    
    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.is_hovered and self.action:
                return self.action()
        return None

class Slider:
    def __init__(self, x, y, width, min_val, max_val, initial_val, label):
        self.x = x
        self.y = y
        self.width = width
        self.height = 8
        self.min = min_val
        self.max = max_val
        self.value = initial_val
        self.dragging = False
        self.knob_radius = 10
        self.label = label
    
    def draw(self, surface):
        # Draw track
        pygame.draw.rect(surface, (60, 60, 80), (self.x, self.y, self.width, self.height), border_radius=4)
        
        # Calculate knob position
        knob_x = int(self.x + (self.value - self.min) / (self.max - self.min) * (self.width - 2 * self.knob_radius) + self.knob_radius)
        
        # Draw filled progress
        pygame.draw.rect(surface, (100, 150, 255, 100), 
                        (self.x, self.y, knob_x - self.x + self.knob_radius, self.height), 
                        border_radius=4)
        
        # Draw knob
        pygame.draw.circle(surface, (100, 180, 255) if not self.dragging else (150, 200, 255), 
                          (knob_x, self.y + self.height // 2), self.knob_radius)
        
        # Draw label and value
        label_surface = FONT_SMALL.render(f"{self.label}: {int(self.value)}", True, TEXT_COLOR)
        surface.blit(label_surface, (self.x, self.y - 20))
    
    def handle_event(self, event):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        knob_x = int(self.x + (self.value - self.min) / (self.max - self.min) * (self.width - 2 * self.knob_radius) + self.knob_radius)
        knob_rect = pygame.Rect(knob_x - self.knob_radius, 
                              self.y + self.height // 2 - self.knob_radius,
                              self.knob_radius * 2, 
                              self.knob_radius * 2)
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            if knob_rect.collidepoint(mouse_x, mouse_y):
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            # Update value based on mouse position
            relative_x = max(0, min(mouse_x - self.x, self.width))
            self.value = self.min + (relative_x / self.width) * (self.max - self.min)
            return True
            
        return False

class SortingVisualizer:
    def __init__(self):
        self.width = WINDOW_WIDTH
        self.height = WINDOW_HEIGHT
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
        self.original_size = (self.width, self.height)
        pygame.display.set_caption("Sorting Algorithm Visualizer")
        self.clock = pygame.time.Clock()
        self.running = True
        self.sorting = False
        self.paused = False
        self.algorithm = Algorithm.BUBBLE_SORT
        self.comparisons = 0
        self.array_accesses = 0
        self.sorting_start_time = 0
        
        # Initialize array and bars
        self.array_size = 100
        self.min_value = 10
        self.max_value = MAX_BAR_HEIGHT
        self.array = []
        self.reset_array()
        
        # Initialize UI elements
        self.buttons = []
        self.sliders = []
        self.setup_ui()
        
        # Animation variables
        self.highlighted = set()
        self.sorted_indices = set()
        self.animation_speed = 60
    
    def play_sound(self, value):
        if not SOUND_ENABLED:
            return
            
        try:
            # Map array value to frequency (higher bars = higher pitch)
            freq = SOUND_FREQ_MIN + (value / self.max_value) * (SOUND_FREQ_MAX - SOUND_FREQ_MIN)
            duration = 50  # ms
            sample_rate = 44100
            n_samples = int(sample_rate * duration / 1000.0)
            buf = [(math.sin(2 * math.pi * freq * x / sample_rate) * 0.5) for x in range(n_samples)]
            sound = pygame.mixer.Sound(buffer=array.array('h', [int(x * 32767) for x in buf]).tobytes())
            sound.set_volume(0.1)  # Lower volume to be less intrusive
            sound.play(maxtime=duration)
        except:
            pass  # Ignore sound errors
    
    def toggle_fullscreen(self):
        global FULLSCREEN, WINDOW_WIDTH, WINDOW_HEIGHT
        
        if not FULLSCREEN:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            WINDOW_WIDTH, WINDOW_HEIGHT = self.screen.get_size()
            FULLSCREEN = True
        else:
            self.screen = pygame.display.set_mode(self.original_size, pygame.RESIZABLE)
            WINDOW_WIDTH, WINDOW_HEIGHT = self.original_size
            FULLSCREEN = False
        
        # Recreate UI elements for new window size
        self.setup_ui()
    
    def handle_resize(self, size):
        if not FULLSCREEN:
            self.width, self.height = size
            self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
            self.original_size = (self.width, self.height)
            self.setup_ui()
    
    def setup_ui(self):
        # Clear existing UI elements
        self.buttons = []
        self.sliders = []
        
        # Calculate button positions based on window size
        button_width = 120
        button_height = 35
        start_x = 20
        start_y = 20
        spacing = 10
        
        # Ensure we have enough space for controls
        self.control_panel_height = CONTROL_PANEL_HEIGHT
        
        for i, algo in enumerate(Algorithm):
            x = start_x + (i % 4) * (button_width + spacing)
            y = start_y + (i // 4) * (button_height + spacing)
            self.buttons.append(Button(
                x, y, button_width, button_height, 
                algo.value,
                lambda a=algo: self.set_algorithm(a)
            ))
        
        # Control buttons
        control_y = 80
        self.buttons.append(Button(
            start_x, control_y, 100, 35, 
            "Reset Array",
            self.reset_array
        ))
        
        self.buttons.append(Button(
            start_x + 110, control_y, 100, 35, 
            "Start Sort",
            self.start_sorting
        ))
        
        # Sliders
        slider_width = 200
        self.sliders.append(Slider(
            self.width - slider_width - 20, 20, 
            slider_width, 5, 200, self.array_size, "Array Size"
        ))
        
        self.sliders.append(Slider(
            self.width - slider_width - 20, 60, 
            slider_width, 1, 120, 60, "Speed"
        ))
    
    def set_algorithm(self, algo):
        if not self.sorting:
            self.algorithm = algo
            print(f"Selected algorithm: {algo.value}")
    
    def reset_array(self):
        if not self.sorting:
            # Ensure array size is at least 5 and at most 200
            self.array_size = max(5, min(200, self.array_size))
            
            # Generate array with unique values to avoid duplicate heights
            values = list(range(self.min_value, self.min_value + self.array_size * 2))
            random.shuffle(values)
            self.array = values[:self.array_size]
            
            # Scale values to fit visualization
            min_val = min(self.array)
            max_val = max(self.array) or 1  # Avoid division by zero
            self.array = [int(((x - min_val) / (max_val - min_val)) * (self.max_value - self.min_value) + self.min_value) 
                         for x in self.array]
            
            self.sorted_indices = set()
            self.highlighted = set()
            self.comparisons = 0
            self.array_accesses = 0
    
    def start_sorting(self):
        if not self.sorting and not self.paused:
            self.sorting = True
            self.paused = False
            self.sorted_indices = set()
            self.highlighted = set()
            self.comparisons = 0
            self.array_accesses = 0
            self.sorting_start_time = time.time()
            
            if self.algorithm == Algorithm.BUBBLE_SORT:
                self.sorting_generator = self.bubble_sort()
            elif self.algorithm == Algorithm.SELECTION_SORT:
                self.sorting_generator = self.selection_sort()
            elif self.algorithm == Algorithm.INSERTION_SORT:
                self.sorting_generator = self.insertion_sort()
            elif self.algorithm == Algorithm.MERGE_SORT:
                self.sorting_generator = self.merge_sort(0, len(self.array) - 1)
            elif self.algorithm == Algorithm.QUICK_SORT:
                self.sorting_generator = self.quick_sort(0, len(self.array) - 1)
            elif self.algorithm == Algorithm.HEAP_SORT:
                self.sorting_generator = self.heap_sort()
    
    def draw(self):
        # Draw background with gradient
        for y in range(0, self.height, 2):
            # Calculate gradient from dark to slightly lighter
            color = (18, 18, 29 + int(10 * (y / self.height)))
            pygame.draw.line(self.screen, color, (0, y), (self.width, y))
        
        # Draw control panel background
        pygame.draw.rect(self.screen, (25, 25, 40), (0, 0, self.width, self.control_panel_height))
        
        # Draw title
        title = FONT_LARGE.render("Sorting Algorithm Visualizer", True, TEXT_COLOR)
        self.screen.blit(title, (self.width // 2 - title.get_width() // 2, 10))
        
        # Calculate visualization area
        vis_start_y = self.control_panel_height
        vis_height = self.height - self.control_panel_height - BOTTOM_MARGIN
        
        # Draw array as bars
        bar_width = (self.width - 2 * SIDE_MARGIN) / len(self.array) - MARGIN
        max_height = vis_height - 20  # Some padding at the bottom
        
        for i, value in enumerate(self.array):
            x = SIDE_MARGIN + i * (bar_width + MARGIN)
            height = (value / self.max_value) * max_height
            y = vis_start_y + (vis_height - height)  # Position from the top of visualization area
            
            # Determine bar color
            if i in self.highlighted:
                color = COMPARE_COLOR
            elif i in self.sorted_indices:
                color = SORTED_COLOR
            else:
                color = BAR_COLOR
            
            # Draw bar with gradient
            for j in range(int(bar_width)):
                shade = 0.9 + 0.1 * (j / bar_width)
                pygame.draw.rect(
                    self.screen, 
                    (min(255, int(color[0] * shade)), 
                     min(255, int(color[1] * shade)), 
                     min(255, int(color[2] * shade))),
                    (x + j, y, 1, height)
                )
            
            # Draw bar outline
            pygame.draw.rect(
                self.screen, 
                (color[0]//2, color[1]//2, color[2]//2), 
                (x, y, bar_width, height), 
                1
            )
        
        # Draw UI elements
        for button in self.buttons:
            button.draw(self.screen)
            
        for slider in self.sliders:
            slider.draw(self.screen)
        
        # Draw stats panel background
        stats_panel_y = self.height - BOTTOM_MARGIN + 10
        pygame.draw.rect(self.screen, (25, 25, 40), (0, stats_panel_y - 10, self.width, BOTTOM_MARGIN))
        
        # Draw stats
        stats_y = stats_panel_y
        stats = [
            f"Algorithm: {self.algorithm.value}",
            f"Comparisons: {self.comparisons}",
            f"Array Accesses: {self.array_accesses}",
            f"Time: {time.time() - self.sorting_start_time:.2f}s" if self.sorting else ""
        ]
        
        x = 20
        for stat in stats:
            if stat:
                text = FONT_SMALL.render(stat, True, TEXT_COLOR)
                self.screen.blit(text, (x, stats_y))
                x += text.get_width() + 20
        
        pygame.display.flip()
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif event.key == pygame.K_m:  # Mute toggle
                    global SOUND_ENABLED
                    SOUND_ENABLED = not SOUND_ENABLED
            elif event.type == pygame.VIDEORESIZE:
                self.handle_resize(event.size)
            
            # Handle button events
            for button in self.buttons:
                result = button.handle_event(event)
                if result is not None:
                    return result
            
            # Handle slider events
            for slider in self.sliders:
                if slider.handle_event(event):
                    if slider.label == "Array Size":
                        self.array_size = int(slider.value)
                        self.reset_array()
                    elif slider.label == "Speed":
                        self.animation_speed = int(slider.value)
    
    def update(self):
        if self.sorting and not self.paused:
            try:
                # Get the next state from the generator
                next(self.sorting_generator)
                # Control animation speed
                self.clock.tick(self.animation_speed)
            except StopIteration:
                self.sorting = False
                self.sorted_indices = set(range(len(self.array)))
    
    # Sorting Algorithms
    def bubble_sort(self):
        n = len(self.array)
        for i in range(n):
            for j in range(0, n - i - 1):
                self.highlighted = {j, j + 1}
                self.comparisons += 1
                self.array_accesses += 2
                if self.array[j] > self.array[j + 1]:
                    self.array[j], self.array[j + 1] = self.array[j + 1], self.array[j]
                    self.array_accesses += 2
                    if SOUND_ENABLED:
                        self.play_sound((self.array[j] + self.array[j+1]) / 2)
                yield
            self.sorted_indices.add(n - 1 - i)
        self.highlighted = set()
    
    def selection_sort(self):
        n = len(self.array)
        for i in range(n):
            min_idx = i
            for j in range(i + 1, n):
                self.highlighted = {i, j, min_idx}
                self.comparisons += 1
                self.array_accesses += 1
                if self.array[j] < self.array[min_idx]:
                    min_idx = j
                yield
            self.array[i], self.array[min_idx] = self.array[min_idx], self.array[i]
            self.array_accesses += 2
            self.sorted_indices.add(i)
            yield
        self.highlighted = set()
    
    def insertion_sort(self):
        for i in range(1, len(self.array)):
            key = self.array[i]
            j = i - 1
            self.array_accesses += 1
            while j >= 0 and key < self.array[j]:
                self.highlighted = {j, j + 1}
                self.comparisons += 1
                self.array_accesses += 1
                self.array[j + 1] = self.array[j]
                j -= 1
                yield
            self.array[j + 1] = key
            self.array_accesses += 1
            self.sorted_indices.add(i)
            yield
        self.highlighted = set()
    
    def merge_sort(self, l, r):
        if l < r:
            m = (l + r) // 2
            yield from self.merge_sort(l, m)
            yield from self.merge_sort(m + 1, r)
            yield from self.merge(l, m, r)
    
    def merge(self, l, m, r):
        n1 = m - l + 1
        n2 = r - m
        
        L = [0] * n1
        R = [0] * n2
        
        for i in range(n1):
            L[i] = self.array[l + i]
            self.array_accesses += 1
            
        for j in range(n2):
            R[j] = self.array[m + 1 + j]
            self.array_accesses += 1
            
        i = j = 0
        k = l
        
        while i < n1 and j < n2:
            self.highlighted = {k, l + i, m + 1 + j}
            self.comparisons += 1
            self.array_accesses += 2
            
            if L[i] <= R[j]:
                self.array[k] = L[i]
                i += 1
            else:
                self.array[k] = R[j]
                j += 1
            self.array_accesses += 1
            k += 1
            yield
            
        while i < n1:
            self.array[k] = L[i]
            self.array_accesses += 1
            i += 1
            k += 1
            yield
            
        while j < n2:
            self.array[k] = R[j]
            self.array_accesses += 1
            j += 1
            k += 1
            yield
    
    def quick_sort(self, low, high):
        if low < high:
            pi = yield from self.partition(low, high)
            self.sorted_indices.add(pi)
            yield from self.quick_sort(low, pi - 1)
            yield from self.quick_sort(pi + 1, high)
    
    def partition(self, low, high):
        pivot = self.array[high]
        self.array_accesses += 1
        i = low - 1
        
        for j in range(low, high):
            self.highlighted = {i + 1, j, high}
            self.comparisons += 1
            self.array_accesses += 1
            if self.array[j] < pivot:
                i += 1
                self.array[i], self.array[j] = self.array[j], self.array[i]
                self.array_accesses += 2
            yield
            
        self.array[i + 1], self.array[high] = self.array[high], self.array[i + 1]
        self.array_accesses += 2
        return i + 1
    
    def heap_sort(self):
        n = len(self.array)
        
        for i in range(n // 2 - 1, -1, -1):
            yield from self.heapify(n, i)
            
        for i in range(n - 1, 0, -1):
            self.array[0], self.array[i] = self.array[i], self.array[0]
            self.array_accesses += 2
            self.sorted_indices.add(i)
            yield from self.heapify(i, 0)
            
        self.sorted_indices.add(0)
        self.highlighted = set()
    
    def heapify(self, n, i):
        largest = i
        l = 2 * i + 1
        r = 2 * i + 2
        
        if l < n:
            self.highlighted = {i, l, largest}
            self.comparisons += 1
            self.array_accesses += 1
            if self.array[l] > self.array[largest]:
                largest = l
            yield
            
        if r < n:
            self.highlighted = {i, r, largest}
            self.comparisons += 1
            self.array_accesses += 1
            if self.array[r] > self.array[largest]:
                largest = r
            yield
            
        if largest != i:
            self.array[i], self.array[largest] = self.array[largest], self.array[i]
            self.array_accesses += 2
            yield from self.heapify(n, largest)
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    visualizer = SortingVisualizer()
    visualizer.run()
