
import os
import json
import random

from kivy.app import App
from kivy.clock import Clock
from kivy.utils import get_color_from_hex
from kivy.core.audio import SoundLoader
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView

try:
    from android.permissions import request_permissions, Permission
    ANDROID = True
except ImportError:
    ANDROID = False


PURPLE = "#8B35FF"
WHITE = "#FFFFFF"
MUSIC_EXTENSIONS = (".mp3", ".wav", ".ogg", ".m4a", ".flac")


class FrankyMusic(App):

    def build(self):
        self.title = "FRANKY MUSIC PLAYER PRO"
        self.sound = None
        self.songs = []
        self.index = -1
        self.favorites_list = []
        self.repeat_on = False
        self.shuffle_on = False
        self.current_view = "all"

        self.data_file = os.path.join(
            self.user_data_dir, "favorites.json"
        )
        self.load_favorites()

        root = BoxLayout(
            orientation="vertical",
            padding=12,
            spacing=9
        )

        root.add_widget(Label(
            text="[b]FRANKY MUSIC PRO[/b]",
            markup=True,
            font_size=25,
            color=get_color_from_hex("#D9A7FF"),
            size_hint_y=None,
            height=55
        ))

        self.song_label = Label(
            text="🎧 NO SONG PLAYING",
            color=get_color_from_hex(WHITE),
            font_size=17,
            size_hint_y=None,
            height=65
        )
        root.add_widget(self.song_label)

        self.status = Label(
            text="OFFLINE MUSIC PLAYER",
            color=get_color_from_hex(PURPLE),
            size_hint_y=None,
            height=30
        )
        root.add_widget(self.status)

        search = TextInput(
            hint_text="Search your songs...",
            multiline=False,
            size_hint_y=None,
            height=48
        )
        search.bind(text=self.search_songs)
        root.add_widget(search)

        controls = BoxLayout(
            size_hint_y=None,
            height=58,
            spacing=5
        )

        for name, action in [
            ("⏮", self.previous),
            ("▶", self.play),
            ("⏸", self.pause),
            ("⏭", self.next_song)
        ]:
            controls.add_widget(self.make_button(name, action))

        root.add_widget(controls)

        controls2 = BoxLayout(
            size_hint_y=None,
            height=48,
            spacing=5
        )

        for name, action in [
            ("SCAN", self.scan_music),
            ("♥ FAV", self.show_favorites),
            ("SHUFFLE", self.shuffle),
            ("REPEAT", self.repeat)
        ]:
            controls2.add_widget(self.make_button(name, action))

        root.add_widget(controls2)

        self.playlist = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=5
        )
        self.playlist.bind(
            minimum_height=self.playlist.setter("height")
        )

        scroll = ScrollView()
        scroll.add_widget(self.playlist)
        root.add_widget(scroll)

        self.refresh_playlist()

        if ANDROID:
            Clock.schedule_once(self.ask_permission, 2)

        Clock.schedule_interval(self.check_song, 1)

        return root

    def make_button(self, text, action):
        btn = Button(
            text=text,
            background_normal="",
            background_color=get_color_from_hex("#542080"),
            color=get_color_from_hex(WHITE)
        )
        btn.bind(on_press=action)
        return btn

    def ask_permission(self, dt):
        if ANDROID:
            try:
                request_permissions([
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.READ_MEDIA_AUDIO
                ])
            except Exception as e:
                self.status.text = str(e)

    def scan_music(self, instance):
        self.songs = []
        roots = ["/storage/emulated/0", "/sdcard"]
        visited = set()

        for root in roots:
            if not os.path.isdir(root):
                continue

            for current, dirs, files in os.walk(root):
                dirs[:] = [
                    d for d in dirs
                    if not d.startswith(".")
                    and d not in ("Android", "obb", "data")
                ]

                for filename in files:
                    if filename.lower().endswith(MUSIC_EXTENSIONS):
                        path = os.path.join(current, filename)
                        if path not in visited:
                            visited.add(path)
                            self.songs.append(path)

        self.songs.sort(
            key=lambda x: os.path.basename(x).lower()
        )
        self.index = -1
        self.current_view = "all"
        self.refresh_playlist()
        self.status.text = str(len(self.songs)) + " MUSIC FILES FOUND"

    def refresh_playlist(self, songs=None):
        self.playlist.clear_widgets()
        items = self.songs if songs is None else songs

        for path in items:
            btn = Button(
                text="🎵 " + os.path.basename(path),
                size_hint_y=None,
                height=48,
                background_normal="",
                background_color=get_color_from_hex("#28103F"),
                color=get_color_from_hex(WHITE)
            )
            btn.bind(
                on_press=lambda obj, p=path: self.load_song(p)
            )
            self.playlist.add_widget(btn)

    def search_songs(self, instance, value):
        matches = [
            p for p in self.songs
            if value.lower() in os.path.basename(p).lower()
        ]
        self.refresh_playlist(matches)

    def load_song(self, path):
        if self.sound:
            self.sound.stop()

        self.sound = SoundLoader.load(path)

        if not self.sound:
            self.status.text = "UNABLE TO PLAY THIS FILE"
            return

        try:
            self.index = self.songs.index(path)
        except ValueError:
            self.index = -1

        self.song_label.text = os.path.basename(path)
        self.sound.play()
        self.status.text = "NOW PLAYING"

    def play(self, instance):
        if self.sound:
            self.sound.play()
        elif self.songs:
            self.load_song(self.songs[0])
        else:
            self.status.text = "PRESS SCAN FIRST"

    def pause(self, instance):
        if self.sound:
            self.sound.stop()
            self.status.text = "PAUSED"

    def next_song(self, instance):
        if not self.songs:
            return

        if self.shuffle_on and len(self.songs) > 1:
            choices = [i for i in range(len(self.songs))
                       if i != self.index]
            self.index = random.choice(choices)
        else:
            self.index = (self.index + 1) % len(self.songs)

        self.load_song(self.songs[self.index])

    def previous(self, instance):
        if not self.songs:
            return

        self.index = (self.index - 1) % len(self.songs)
        self.load_song(self.songs[self.index])

    def shuffle(self, instance):
        self.shuffle_on = not self.shuffle_on
        self.status.text = (
            "SHUFFLE ON" if self.shuffle_on else "SHUFFLE OFF"
        )

    def repeat(self, instance):
        self.repeat_on = not self.repeat_on
        self.status.text = (
            "REPEAT ON" if self.repeat_on else "REPEAT OFF"
        )

    def check_song(self, dt):
        if not self.sound:
            return

        if self.sound.state == "stop":
            if self.repeat_on:
                self.sound.play()
            elif self.songs and self.index >= 0:
                self.next_song(None)

    def load_favorites(self):
        try:
            with open(self.data_file, "r") as f:
                self.favorites_list = json.load(f)
        except Exception:
            self.favorites_list = []

    def save_favorites(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        with open(self.data_file, "w") as f:
            json.dump(self.favorites_list, f)

    def show_favorites(self, instance):
        if self.current_view == "favorites":
            self.current_view = "all"
            self.refresh_playlist()
            self.status.text = "ALL SONGS"
        else:
            self.current_view = "favorites"
            available = [
                p for p in self.favorites_list
                if os.path.exists(p)
            ]
            self.refresh_playlist(available)
            self.status.text = "FAVORITES"

    def on_stop(self):
        if self.sound:
            self.sound.stop()


FrankyMusic().run()

