import subprocess
import pandas as pd 

difficulty_levels = ['Easy', 'Moderate', 'Challenging']
grid_sizes = ['3x4', '3x5', '4x4', '4x5', '4x6', '4x7']
LIMIT = 60


def get_count(difficulty, grid_size):
    df = pd.read_csv('grid-puzzles.csv')
    filter = df[(df['Difficulty'] == difficulty) & (df['Grid'] == grid_size)]
    return filter.shape[0]


for difficulty in difficulty_levels:
    for grid in grid_sizes:
        while get_count(difficulty, grid) < LIMIT:
            subprocess.run(['python', 'main.py', f'difficulty={difficulty}', f'grid={grid}'])