import tkinter
import tkinter.messagebox
import customtkinter

customtkinter.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
customtkinter.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"


class App(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        # ——————————————————————————————————————————————————————————————————————————————————————————————————————————————
        #
        # Window setup
        #
        # ——————————————————————————————————————————————————————————————————————————————————————————————————————————————

        # Configure window
        self.title("Modbus Simulator")
        self.geometry(f"{1100}x{580}")

        # Configure grid layout (4x4)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure((2, 3), weight=0)
        self.grid_rowconfigure((0, 1, 2), weight=1)

        # Init widget elements
        self.scrollable_frame = None
        self.exact_list = []
        self.scrollable_frame_switches = None

        # ——————————————————————————————————————————————————————————————————————————————————————————————————————————————
        #
        # Create Sidebar
        #
        # ——————————————————————————————————————————————————————————————————————————————————————————————————————————————

        # create sidebar frame
        self.sidebar_frame = customtkinter.CTkFrame(self, width=140, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        # Create title label
        self.logo_label = customtkinter.CTkLabel(self.sidebar_frame, text="Modbus Server",
                                                 font=customtkinter.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # Theme selector
        self.appearance_mode_label = customtkinter.CTkLabel(self.sidebar_frame, text="Appearance Mode:", anchor="w")
        self.appearance_mode_label.grid(row=5, column=0, padx=20, pady=(10, 0))
        self.appearance_mode_optionemenu = customtkinter.CTkOptionMenu(self.sidebar_frame,
                                                                       values=["Light", "Dark", "System"],
                                                                       command=self.change_appearance_mode_event)
        self.appearance_mode_optionemenu.grid(row=6, column=0, padx=20, pady=(10, 10))

        # Scaling selector
        self.scaling_label = customtkinter.CTkLabel(self.sidebar_frame, text="UI Scaling:", anchor="w")
        self.scaling_label.grid(row=7, column=0, padx=20, pady=(10, 0))
        self.scaling_optionemenu = customtkinter.CTkOptionMenu(self.sidebar_frame,
                                                               values=["80%", "90%", "100%", "110%", "120%"],
                                                               command=self.change_scaling_event)
        self.scaling_optionemenu.grid(row=8, column=0, padx=20, pady=(10, 20))

        # ——————————————————————————————————————————————————————————————————————————————————————————————————————————————
        #
        # Main Screen
        #
        # ——————————————————————————————————————————————————————————————————————————————————————————————————————————————

        # create main entry and button
        self.entry = customtkinter.CTkEntry(self, placeholder_text="CTkEntry")
        self.entry.grid(row=3, column=1, columnspan=2, padx=(20, 0), pady=(20, 20), sticky="nsew")

        self.main_button_1 = customtkinter.CTkButton(master=self, fg_color="transparent", border_width=2,
                                                     text_color=("gray10", "#DCE4EE"),
                                                     command=self.get_all_table_values)
        self.main_button_1.grid(row=3, column=3, padx=(20, 20), pady=(20, 20), sticky="nsew")

        # Create a table entry
        #
        self.create_table(self.exact_list)

        # # create textbox
        # self.textbox = customtkinter.CTkTextbox(self, width=250)
        # self.textbox.grid(row=0, column=1, padx=(20, 0), pady=(20, 0), sticky="nsew")

        # # create tabview
        # self.tabview = customtkinter.CTkTabview(self, width=250)
        # self.tabview.grid(row=0, column=2, padx=(20, 0), pady=(20, 0), sticky="nsew")
        # self.tabview.add("CTkTabview")
        # self.tabview.add("Tab 2")
        # self.tabview.add("Tab 3")
        # self.tabview.tab("CTkTabview").grid_columnconfigure(0, weight=1)  # configure grid of individual tabs
        # self.tabview.tab("Tab 2").grid_columnconfigure(0, weight=1)
        #
        # self.optionmenu_1 = customtkinter.CTkOptionMenu(self.tabview.tab("CTkTabview"), dynamic_resizing=False,
        #                                                 values=["Value 1", "Value 2", "Value Long Long Long"])
        # self.optionmenu_1.grid(row=0, column=0, padx=20, pady=(20, 10))
        # self.combobox_1 = customtkinter.CTkComboBox(self.tabview.tab("CTkTabview"),
        #                                             values=["Value 1", "Value 2", "Value Long....."])
        # self.combobox_1.grid(row=1, column=0, padx=20, pady=(10, 10))
        # self.string_input_button = customtkinter.CTkButton(self.tabview.tab("CTkTabview"), text="Open CTkInputDialog",
        #                                                    command=self.open_input_dialog_event)
        # self.string_input_button.grid(row=2, column=0, padx=20, pady=(10, 10))
        # self.label_tab_2 = customtkinter.CTkLabel(self.tabview.tab("Tab 2"), text="CTkLabel on Tab 2")
        # self.label_tab_2.grid(row=0, column=0, padx=20, pady=20)

        # # create radiobutton frame
        # self.radiobutton_frame = customtkinter.CTkFrame(self)
        # self.radiobutton_frame.grid(row=0, column=3, padx=(20, 20), pady=(20, 0), sticky="nsew")
        # self.radio_var = tkinter.IntVar(value=0)
        # self.label_radio_group = customtkinter.CTkLabel(master=self.radiobutton_frame, text="CTkRadioButton Group:")
        # self.label_radio_group.grid(row=0, column=2, columnspan=1, padx=10, pady=10, sticky="")
        # self.radio_button_1 = customtkinter.CTkRadioButton(master=self.radiobutton_frame, variable=self.radio_var, value=0)
        # self.radio_button_1.grid(row=1, column=2, pady=10, padx=20, sticky="n")
        # self.radio_button_2 = customtkinter.CTkRadioButton(master=self.radiobutton_frame, variable=self.radio_var, value=1)
        # self.radio_button_2.grid(row=2, column=2, pady=10, padx=20, sticky="n")
        # self.radio_button_3 = customtkinter.CTkRadioButton(master=self.radiobutton_frame, variable=self.radio_var, value=2)
        # self.radio_button_3.grid(row=3, column=2, pady=10, padx=20, sticky="n")

        # create slider and progressbar frame
        self.slider_progressbar_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self.slider_progressbar_frame.grid(row=1, column=1, padx=(20, 0), pady=(20, 0), sticky="nsew")
        self.slider_progressbar_frame.grid_columnconfigure(0, weight=1)
        self.slider_progressbar_frame.grid_rowconfigure(4, weight=1)
        self.seg_button_1 = customtkinter.CTkSegmentedButton(self.slider_progressbar_frame)
        self.seg_button_1.grid(row=0, column=0, padx=(20, 10), pady=(10, 10), sticky="ew")
        self.progressbar_1 = customtkinter.CTkProgressBar(self.slider_progressbar_frame)
        self.progressbar_1.grid(row=1, column=0, padx=(20, 10), pady=(10, 10), sticky="ew")
        self.progressbar_2 = customtkinter.CTkProgressBar(self.slider_progressbar_frame)
        self.progressbar_2.grid(row=2, column=0, padx=(20, 10), pady=(10, 10), sticky="ew")
        self.slider_1 = customtkinter.CTkSlider(self.slider_progressbar_frame, from_=0, to=1, number_of_steps=4)
        self.slider_1.grid(row=3, column=0, padx=(20, 10), pady=(10, 10), sticky="ew")
        self.slider_2 = customtkinter.CTkSlider(self.slider_progressbar_frame, orientation="vertical")
        self.slider_2.grid(row=0, column=1, rowspan=5, padx=(10, 10), pady=(10, 10), sticky="ns")
        self.progressbar_3 = customtkinter.CTkProgressBar(self.slider_progressbar_frame, orientation="vertical")
        self.progressbar_3.grid(row=0, column=2, rowspan=5, padx=(10, 20), pady=(10, 10), sticky="ns")

        # create checkbox and switch frame
        self.checkbox_slider_frame = customtkinter.CTkFrame(self)
        self.checkbox_slider_frame.grid(row=1, column=3, padx=(20, 20), pady=(20, 0), sticky="nsew")
        self.checkbox_1 = customtkinter.CTkCheckBox(master=self.checkbox_slider_frame)
        self.checkbox_1.grid(row=1, column=0, pady=(20, 0), padx=20, sticky="n")
        self.checkbox_2 = customtkinter.CTkCheckBox(master=self.checkbox_slider_frame)
        self.checkbox_2.grid(row=2, column=0, pady=(20, 0), padx=20, sticky="n")
        self.checkbox_3 = customtkinter.CTkCheckBox(master=self.checkbox_slider_frame)
        self.checkbox_3.grid(row=3, column=0, pady=20, padx=20, sticky="n")

        # set default values
        self.checkbox_3.configure(state="disabled")
        self.checkbox_1.select()
        # self.scrollable_frame_switches[0].select()
        # self.scrollable_frame_switches[4].select()
        # self.radio_button_3.configure(state="disabled")
        self.appearance_mode_optionemenu.set("Dark")
        self.scaling_optionemenu.set("100%")
        # self.optionmenu_1.set("CTkOptionmenu")
        # self.combobox_1.set("CTkComboBox")
        self.slider_1.configure(command=self.progressbar_2.set)
        self.slider_2.configure(command=self.progressbar_3.set)
        self.progressbar_1.configure(mode="indeterminnate")
        self.progressbar_1.start()
        # self.textbox.insert("0.0", "CTkTextbox\n\n" + "Lorem ipsum dolor sit amet, consetetur sadipscing elitr, sed diam nonumy eirmod tempor invidunt ut labore et dolore magna aliquyam erat, sed diam voluptua.\n\n" * 20)
        self.seg_button_1.configure(values=["CTkSegmentedButton", "Value 2", "Value 3"])
        self.seg_button_1.set("Value 2")

    def open_input_dialog_event(self):
        dialog = customtkinter.CTkInputDialog(text="Type in a number:", title="CTkInputDialog")
        print("CTkInputDialog:", dialog.get_input())

    def change_appearance_mode_event(self, new_appearance_mode: str):
        customtkinter.set_appearance_mode(new_appearance_mode)

    def change_scaling_event(self, new_scaling: str):
        new_scaling_float = int(new_scaling.replace("%", "")) / 100
        customtkinter.set_widget_scaling(new_scaling_float)

    def create_table(self, exact_ind_list):
        """
        This function will generate the table entry with valid widgets attached

        :param exact_ind_list: A list descriptor of all index int values of rows that had an exact value mode chosen
        :return: None
        """

        self.scrollable_frame = customtkinter.CTkScrollableFrame(self, label_text="Adress table")
        self.scrollable_frame.grid(row=0, column=1, columnspan=3, padx=(20, 0), pady=(20, 0), sticky="nsew")
        self.scrollable_frame_switches = []

        height = 5  # De modificat in functie de numarul de adrese
        for row in range(height):
            # Initiate empty list
            _this_iter_elems = []

            # Label the address
            address_label = customtkinter.CTkLabel(master=self.scrollable_frame, text="P - adresa")
            address_label.grid(row=row, column=0, sticky="nsew", padx=5, pady=(0, 10))
            _this_iter_elems.append(address_label)

            # Value type
            values_types = ['Int64', 'Float32']  # to add later
            combobox_1 = customtkinter.CTkComboBox(master=self.scrollable_frame, values=values_types)
            combobox_1.grid(row=row, column=1, sticky="nsew", padx=5, pady=(0, 10))
            _this_iter_elems.append(combobox_1)

            # Insertion mode
            mode_types = ['Random', 'Exact']  # to add later
            combobox_2 = customtkinter.CTkComboBox(master=self.scrollable_frame, values=mode_types,
                                                   command=lambda cb, r=row: self.change_mode_type(r, cb))
            combobox_2.grid(row=row, column=2, sticky="nsew", padx=5, pady=(0, 10))
            _this_iter_elems.append(combobox_2)

            # Minimum range
            entry_1 = customtkinter.CTkEntry(master=self.scrollable_frame, placeholder_text="Min Range")
            entry_1.insert(0, 0)
            entry_1.grid(row=row, column=3, sticky="nsew", padx=5, pady=(0, 10))

            # Maximum range
            entry_2 = customtkinter.CTkEntry(master=self.scrollable_frame, placeholder_text="Max Range")
            entry_2.insert(0, 100)
            entry_2.grid(row=row, column=4, sticky="nsew", padx=5, pady=(0, 10))

            if combobox_2.get() == 'Random':
                entry_1.configure(placeholder_text="Min Range")
                entry_2.configure(placeholder_text="Max Range")

                entry_2.configure(state='normal')

            elif combobox_2.get() == 'Exact':
                entry_1.configure(placeholder_text='Value')
                entry_2.configure(placeholder_text="Disabled")
                entry_2.configure(state='disabled')

            _this_iter_elems.extend([entry_1, entry_2])

            # Add all to story
            self.scrollable_frame_switches.extend(_this_iter_elems)

    def _create_table_random_entry(self, row):
        """
        This function will modify the random entry fields to accept exact mode format

        :param row: Int index value of the row
        :return: None
        """
        # Create the entry objects
        _this_iter_elems = []
        entry_1_index = 3 + 5 * row
        entry_2_index = 4 + 5 * row

        entry_1 = self.scrollable_frame_switches[entry_1_index]
        entry_2 = self.scrollable_frame_switches[entry_2_index]

        # Modify the necessary properties
        entry_1.configure(placeholder_text="Min Range")
        entry_2.grid(row=row, column=4, sticky="nsew", padx=5, pady=(0, 10))

    def _create_table_exact_entry(self, row):
        """
        This function will modify the random entry fields to accept exact mode format

        :param row: Int index value of the row
        :return: None
        """
        # Create the entry objects
        _this_iter_elems = []
        entry_1_index = 3 + 5 * row
        entry_2_index = 4 + 5 * row

        entry_1 = self.scrollable_frame_switches[entry_1_index]
        entry_2 = self.scrollable_frame_switches[entry_2_index]

        # Modify the necessary properties
        entry_1.configure(placeholder_text='Value')
        entry_2.grid_forget()

    def change_mode_type(self, row, selected_value):
        """
        This function will redraw the scrollable frame with the new mode selected
        :param row: Row index
        :param selected_value: The selected value on the combobox, as a string
        :return: None
        """
        print(row, selected_value)

        if selected_value == 'Random':
            _modified_elem = self._create_table_random_entry(row)

        elif selected_value == 'Exact':
            _modified_elem = self._create_table_exact_entry(row)

    def get_all_table_values(self):
        """
        This function will log all the values inserted in the table by the user

        :return: A list of all the logged values
        """
        iteration = 0
        _new_entry_lst = []
        value_logs = []
        for elem in reversed(self.scrollable_frame.grid_slaves()):
            if iteration == 0:
                _new_entry_lst = []

            if type(elem) is customtkinter.CTkLabel:
                _new_entry_lst.append(elem.cget('text'))
            else:
                _new_entry_lst.append(elem.get())
            iteration += 1

            if iteration == 4:
                value_logs.append(_new_entry_lst)

        print(value_logs)
        return value_logs


if __name__ == "__main__":
    app = App()
    app.mainloop()
