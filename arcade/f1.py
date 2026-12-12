import arcade
import math

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Boms"


class MyGame(arcade.Window):
    def __init__(self, width, height, title, start_radius):
        super().__init__(width, height, title)
        self.start_radius = start_radius
        arcade.set_background_color(arcade.color.ASH_GREY)

    def setup(self):
        self.background_color = arcade.color.ASH_GREY
        self.circle_radius = [self.start_radius, 0]
        self.colors = [arcade.color.WHITE, arcade.color.BLACK]
        self.circle_change = 1

    def on_draw(self):
        self.clear()
        for radius, color in zip(self.circle_radius, self.colors):
            arcade.draw_circle_filled(self.width // 2, self.height // 2, radius, color)

    def on_update(self, delta_time):
        self.circle_radius = [radius + self.circle_change for radius in self.circle_radius]
        if self.circle_radius[-1] >= self.start_radius:
            self.circle_radius.append(0)
            if self.colors[-1] == arcade.color.BLACK:
                self.colors.append(arcade.color.WHITE)
            else:
                self.colors.append(arcade.color.BLACK)
        max_radius = math.sqrt((self.width / 2) ** 2 + (self.height / 2) ** 2)
        while self.circle_radius and self.circle_radius[0] > max_radius:
            self.circle_radius.pop(0)
            self.background_color = self.colors.pop(0)


def setup_game(width=800, height=600, title="Boms", start_radius=50):
    game = MyGame(width, height, title, start_radius)
    game.setup()
    return game


def main():
    setup_game(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
    arcade.run()


if __name__ == "__main__":
    main()
