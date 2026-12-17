"""Tkinter front end for the hotel booking system. Run: python app.py"""
from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import Optional
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from hotel import Customer, Hotel

DATE_FMT = "%Y-%m-%d"

def parse_date_str(s: str) -> date:
    try:
        return datetime.strptime(s.strip(), DATE_FMT).date()
    except ValueError:
        raise ValueError("Please enter date as YYYY-MM-DD.")

class HotelApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hotel Booking — OOP Tkinter")
        self.geometry("1120x640")
        self.minsize(980, 560)

        # Model/service
        self.hotel = Hotel("City View Hotel", tax_rate=0.08,
                           data_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "hotel_data.json"))
        if os.path.exists(self.hotel.data_path):
            try:
                self.hotel.load()
            except Exception as e:
                messagebox.showwarning("Load Failed", f"Could not load saved data:\n{e}")
        if not self.hotel.list_rooms(active_only=False):
            self._seed_demo()
        self.protocol("WM_DELETE_WINDOW", self.on_exit)

        # Layout
        self._build_menu()
        self._build_widgets()
        self.refresh_all()

    # ---------- UI Builders ----------
    def _build_menu(self):
        menubar = tk.Menu(self)
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="Save (Ctrl+S)", command=self.on_save)
        filemenu.add_command(label="Load (Ctrl+L)", command=self.on_load)
        filemenu.add_separator()
        filemenu.add_command(label="Exit", command=self.on_exit)
        menubar.add_cascade(label="File", menu=filemenu)

        settings = tk.Menu(menubar, tearoff=0)
        settings.add_command(label="Set Tax Rate", command=self.on_set_tax)
        menubar.add_cascade(label="Settings", menu=settings)

        self.config(menu=menubar)
        # Shortcuts
        self.bind_all("<Control-s>", lambda e: self.on_save())
        self.bind_all("<Control-l>", lambda e: self.on_load())

    def _build_widgets(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.tab_rooms = ttk.Frame(notebook)
        self.tab_avail = ttk.Frame(notebook)
        self.tab_res = ttk.Frame(notebook)

        notebook.add(self.tab_rooms, text="Rooms")
        notebook.add(self.tab_avail, text="Availability & New Reservation")
        notebook.add(self.tab_res, text="Reservations & Payments")

        self._build_rooms_tab()
        self._build_availability_tab()
        self._build_reservations_tab()

    # ----- Rooms Tab -----
    def _build_rooms_tab(self):
        frm = self.tab_rooms

        # Controls
        ctrl = ttk.LabelFrame(frm, text="Add / Update Room")
        ctrl.pack(fill=tk.X, padx=6, pady=6)

        self.r_num = tk.StringVar()
        self.r_type = tk.StringVar(value="Single")
        self.r_cap = tk.StringVar(value="1")
        self.r_price = tk.StringVar(value="6000")
        self.r_active = tk.BooleanVar(value=True)

        ttk.Label(ctrl, text="Number").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(ctrl, textvariable=self.r_num, width=10).grid(row=0, column=1, padx=6, pady=4)
        ttk.Label(ctrl, text="Type").grid(row=0, column=2, padx=6, pady=4, sticky="w")
        ttk.Combobox(ctrl, textvariable=self.r_type, values=["Single","Double","Suite"], width=12, state="readonly").grid(row=0, column=3, padx=6, pady=4)
        ttk.Label(ctrl, text="Capacity").grid(row=0, column=4, padx=6, pady=4, sticky="w")
        ttk.Entry(ctrl, textvariable=self.r_cap, width=8).grid(row=0, column=5, padx=6, pady=4)
        ttk.Label(ctrl, text="Price/Night (PKR)").grid(row=0, column=6, padx=6, pady=4, sticky="w")
        ttk.Entry(ctrl, textvariable=self.r_price, width=12).grid(row=0, column=7, padx=6, pady=4)
        ttk.Checkbutton(ctrl, text="Active", variable=self.r_active).grid(row=0, column=8, padx=6, pady=4)
        ttk.Button(ctrl, text="Add / Update", command=self.on_add_room).grid(row=0, column=9, padx=8, pady=4)
        ttk.Button(ctrl, text="Toggle Active", command=self.on_toggle_room).grid(row=0, column=10, padx=8, pady=4)

        # Treeview
        self.tree_rooms = ttk.Treeview(frm, columns=("num","type","cap","price","active"), show="headings", height=16)
        self.tree_rooms.heading("num", text="Room #")
        self.tree_rooms.column("num", width=80, anchor="center")
        self.tree_rooms.heading("type", text="Type")
        self.tree_rooms.heading("cap", text="Capacity")
        self.tree_rooms.heading("price", text="Price/Night")
        self.tree_rooms.heading("active", text="Active")
        self.tree_rooms.column("type", width=120)
        self.tree_rooms.column("cap", width=80, anchor="center")
        self.tree_rooms.column("price", width=120, anchor="e")
        self.tree_rooms.column("active", width=80, anchor="center")
        self.tree_rooms.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.tree_rooms.bind("<<TreeviewSelect>>", self.on_room_select)

    # ----- Availability Tab -----
    def _build_availability_tab(self):
        frm = self.tab_avail

        top = ttk.LabelFrame(frm, text="Search Availability")
        top.pack(fill=tk.X, padx=6, pady=6)

        self.a_ci = tk.StringVar(value=date.today().isoformat())
        self.a_co = tk.StringVar(value=(date.today() + timedelta(days=1)).isoformat())
        self.a_cap = tk.StringVar(value="1")
        self.a_type = tk.StringVar()

        ttk.Label(top, text="Check-In (YYYY-MM-DD)").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(top, textvariable=self.a_ci, width=14).grid(row=0, column=1, padx=6, pady=4)
        ttk.Label(top, text="Check-Out").grid(row=0, column=2, padx=6, pady=4, sticky="w")
        ttk.Entry(top, textvariable=self.a_co, width=14).grid(row=0, column=3, padx=6, pady=4)
        ttk.Label(top, text="Min Capacity").grid(row=0, column=4, padx=6, pady=4, sticky="w")
        ttk.Entry(top, textvariable=self.a_cap, width=8).grid(row=0, column=5, padx=6, pady=4)
        ttk.Label(top, text="Type (optional)").grid(row=0, column=6, padx=6, pady=4, sticky="w")
        ttk.Combobox(top, textvariable=self.a_type, values=["","Single","Double","Suite"], width=12).grid(row=0, column=7, padx=6, pady=4)
        ttk.Button(top, text="Search", command=self.on_search_availability).grid(row=0, column=8, padx=8, pady=4)

        mid = ttk.LabelFrame(frm, text="Available Rooms")
        mid.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.tree_avail = ttk.Treeview(mid, columns=("num","type","cap","price","total"), show="headings", height=10)
        for c, txt, w in (("num","Room #",80),("type","Type",120),("cap","Capacity",90),
                          ("price","Price/Night",120),("total","Total incl. tax",140)):
            self.tree_avail.heading(c, text=txt)
            self.tree_avail.column(c, width=w, anchor="e" if c in ("price", "total") else "center")
        self.tree_avail.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.tree_avail.bind("<<TreeviewSelect>>", self.on_avail_select)

        bottom = ttk.LabelFrame(frm, text="Create Reservation")
        bottom.pack(fill=tk.X, padx=6, pady=6)

        self.cr_room = tk.StringVar()
        self.cr_name = tk.StringVar()
        self.cr_phone = tk.StringVar()
        self.cr_email = tk.StringVar()
        self.cr_method = tk.StringVar(value="Cash")

        ttk.Label(bottom, text="Room #").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(bottom, textvariable=self.cr_room, width=8).grid(row=0, column=1, padx=6, pady=4)
        ttk.Label(bottom, text="Name").grid(row=0, column=2, padx=6, pady=4, sticky="w")
        ttk.Entry(bottom, textvariable=self.cr_name, width=18).grid(row=0, column=3, padx=6, pady=4)
        ttk.Label(bottom, text="Phone").grid(row=0, column=4, padx=6, pady=4, sticky="w")
        ttk.Entry(bottom, textvariable=self.cr_phone, width=14).grid(row=0, column=5, padx=6, pady=4)
        ttk.Label(bottom, text="Email").grid(row=0, column=6, padx=6, pady=4, sticky="w")
        ttk.Entry(bottom, textvariable=self.cr_email, width=22).grid(row=0, column=7, padx=6, pady=4)
        ttk.Label(bottom, text="Pay Method").grid(row=0, column=8, padx=6, pady=4, sticky="w")
        ttk.Combobox(bottom, textvariable=self.cr_method, values=["Cash","Card","Online"], width=10, state="readonly").grid(row=0, column=9, padx=6, pady=4)
        ttk.Button(bottom, text="Create", command=self.on_create_res).grid(row=0, column=10, padx=8, pady=4)

    # ----- Reservations Tab -----
    def _build_reservations_tab(self):
        frm = self.tab_res

        # Filters / actions
        top = ttk.Frame(frm)
        top.pack(fill=tk.X, padx=6, pady=6)
        ttk.Button(top, text="Refresh", command=self.refresh_reservations).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Active Only", command=lambda: self.refresh_reservations(active_only=True)).pack(side=tk.LEFT, padx=4)
        ttk.Separator(top, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)
        ttk.Button(top, text="Record Payment", command=self.on_record_payment).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Cancel", command=self.on_cancel).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Check-In", command=self.on_check_in).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Check-Out", command=self.on_check_out).pack(side=tk.LEFT, padx=4)

        # Table
        cols = ("res_id","room","guest","ci","co","nights","total","paid","status")
        self.tree_res = ttk.Treeview(frm, columns=cols, show="headings", height=18)
        headers = {
            "res_id":"ID","room":"Room","guest":"Guest",
            "ci":"Check-In","co":"Check-Out","nights":"Nights",
            "total":"Total (PKR)","paid":"Paid","status":"Status"
        }
        widths = {"res_id":80,"room":70,"guest":180,"ci":100,"co":100,"nights":70,"total":110,"paid":60,"status":110}
        anchors = {"guest":"w","total":"e"}
        for c in cols:
            self.tree_res.heading(c, text=headers[c])
            self.tree_res.column(c, width=widths[c], anchor=anchors.get(c, "center"))
        self.tree_res.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

    # ---------- Helpers ----------
    def _seed_demo(self):
        try:
            self.hotel.add_room(101, "Single", 1, 6500.0)
            self.hotel.add_room(102, "Double", 2, 9000.0)
            self.hotel.add_room(201, "Suite", 4, 18000.0)
            self.hotel.add_room(202, "Double", 2, 9500.0)
        except Exception:
            pass

    def get_selected_room_number(self) -> Optional[int]:
        sel = self.tree_rooms.selection()
        if not sel:
            return None
        try:
            return int(self.tree_rooms.set(sel[0], "num"))
        except Exception:
            return None

    def get_selected_reservation_id(self) -> Optional[int]:
        sel = self.tree_res.selection()
        if not sel:
            return None
        try:
            return int(self.tree_res.set(sel[0], "res_id"))
        except Exception:
            return None

    # ---------- Events: Rooms ----------
    def on_add_room(self):
        try:
            number = int(self.r_num.get())
            rtype = self.r_type.get().strip() or "Single"
            cap = int(self.r_cap.get())
            price = float(self.r_price.get())
            if self.hotel.get_room(number):
                room = self.hotel.update_room(number, rtype, cap, price)
                verb = "updated"
            else:
                room = self.hotel.add_room(number, rtype, cap, price)
                verb = "added"
            if room.is_active != self.r_active.get():
                self.hotel.set_room_active(number, self.r_active.get())
            self._commit()
            messagebox.showinfo("Saved", f"Room {room.number} {verb}.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_toggle_room(self):
        number = self.get_selected_room_number()
        if number is None:
            messagebox.showinfo("Select", "Please select a room in the table.")
            return
        try:
            room = self.hotel.get_room(number)
            if not room:
                raise ValueError("Room not found.")
            if room.is_active and self.hotel.has_upcoming_reservations(number):
                if not messagebox.askyesno("Upcoming bookings",
                        f"Room {number} has upcoming reservations. Deactivate it anyway?\n"
                        "(Existing reservations are kept; it just won't be offered for new bookings.)"):
                    return
            self.hotel.set_room_active(number, not room.is_active)
            self._commit()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_room_select(self, _e=None):
        number = self.get_selected_room_number()
        if number is None:
            return
        room = self.hotel.get_room(number)
        if not room:
            return
        self.r_num.set(str(room.number))
        self.r_type.set(room.room_type)
        self.r_cap.set(str(room.capacity))
        self.r_price.set(str(room.price_per_night))
        self.r_active.set(room.is_active)

    # ---------- Events: Availability & Reservation ----------
    def on_search_availability(self):
        try:
            ci = parse_date_str(self.a_ci.get())
            co = parse_date_str(self.a_co.get())
            cap = int(self.a_cap.get() or "1")
            rtype = (self.a_type.get() or "").strip() or None
            rooms = self.hotel.available_rooms(ci, co, cap, rtype)
            self.tree_avail.delete(*self.tree_avail.get_children())
            for r in rooms:
                total = self.hotel.compute_price(r.number, ci, co)
                self.tree_avail.insert("", tk.END, iid=f"avail-{r.number}",
                                       values=(r.number, r.room_type, r.capacity, f"{r.price_per_night:,.2f}", f"{total:,.2f}"))
            if not rooms:
                messagebox.showinfo("No Availability", "No rooms match the criteria.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_avail_select(self, _e=None):
        sel = self.tree_avail.selection()
        if sel:
            self.cr_room.set(self.tree_avail.set(sel[0], "num"))

    def on_create_res(self):
        try:
            number = int(self.cr_room.get())
            name = self.cr_name.get().strip()
            phone = self.cr_phone.get().strip()
            email = self.cr_email.get().strip()
            method = self.cr_method.get().strip() or "Cash"
            ci = parse_date_str(self.a_ci.get())
            co = parse_date_str(self.a_co.get())
            if not name:
                raise ValueError("Guest name is required.")
            customer = Customer(name, phone, email)
            res = self.hotel.create_reservation(number, customer, ci, co, method)
            pay_now = messagebox.askyesno("Reservation Created", f"Reservation #{res.reservation_id}\nTotal: {res.total_price:.2f} {res.payment.currency}\n\nMark payment as received now?")
            if pay_now:
                note = simpledialog.askstring("Payment Note", "Any note? (optional)") or ""
                self.hotel.record_payment(res.reservation_id, note)
            self._commit()
            self.tree_avail.delete(*self.tree_avail.get_children())
            self.cr_room.set("")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------- Events: Reservations Tab ----------
    def on_record_payment(self):
        res_id = self.get_selected_reservation_id()
        if res_id is None:
            messagebox.showinfo("Select", "Select a reservation first.")
            return
        try:
            note = simpledialog.askstring("Payment Note", "Any note? (optional)") or ""
            self.hotel.record_payment(res_id, note)
            self._commit()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_cancel(self):
        res_id = self.get_selected_reservation_id()
        if res_id is None:
            messagebox.showinfo("Select", "Select a reservation first.")
            return
        if not messagebox.askyesno("Confirm", "Cancel this reservation?"):
            return
        try:
            self.hotel.cancel_reservation(res_id)
            self._commit()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_check_in(self):
        res_id = self.get_selected_reservation_id()
        if res_id is None:
            messagebox.showinfo("Select", "Select a reservation first.")
            return
        try:
            self.hotel.check_in(res_id)
            self._commit()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_check_out(self):
        res_id = self.get_selected_reservation_id()
        if res_id is None:
            messagebox.showinfo("Select", "Select a reservation first.")
            return
        try:
            self.hotel.check_out(res_id)
            self._commit()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------- File & Settings ----------
    def on_save(self):
        try:
            self.hotel.save()
            messagebox.showinfo("Saved", f"Data saved to {self.hotel.data_path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_load(self):
        try:
            self.hotel.load()
            self.refresh_all()
            messagebox.showinfo("Loaded", "Data loaded.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_set_tax(self):
        try:
            val = simpledialog.askstring("Tax Rate", "Enter tax rate (e.g., 0.08 for 8%):", initialvalue=str(self.hotel.tax_rate))
            if val is None:
                return
            rate = float(val)
            if rate < 0 or rate > 0.5:
                raise ValueError("Enter a sensible tax rate between 0 and 0.5")
            self.hotel.tax_rate = rate
            self._commit()
            messagebox.showinfo("Updated", f"Tax rate set to {rate*100:.1f}%")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------- Refreshers ----------
    def refresh_rooms(self):
        self.tree_rooms.delete(*self.tree_rooms.get_children())
        for r in sorted(self.hotel.list_rooms(active_only=False), key=lambda x: x.number):
            self.tree_rooms.insert("", tk.END, iid=f"room-{r.number}",
                                   values=(r.number, r.room_type, r.capacity, f"{r.price_per_night:,.2f}", "Yes" if r.is_active else "No"))

    def refresh_reservations(self, active_only: bool = False):
        self.tree_res.delete(*self.tree_res.get_children())
        for r in self.hotel.list_reservations(active_only=active_only):
            self.tree_res.insert("", tk.END, iid=f"res-{r.reservation_id}", values=(
                r.reservation_id, r.room_number, r.customer.name,
                r.check_in.isoformat(), r.check_out.isoformat(),
                r.nights(), f"{r.total_price:,.2f}", "Yes" if r.payment.paid else "No", r.status
            ))

    def _commit(self):
        """Save after every change so nothing is lost if the window is closed."""
        try:
            self.hotel.save()
        except OSError as e:
            messagebox.showerror("Save failed", f"Could not save {self.hotel.data_path}:\n{e}")
        self.refresh_all()

    def on_exit(self):
        self._commit()
        self.destroy()

    def refresh_all(self):
        self.refresh_rooms()
        self.refresh_reservations()


if __name__ == "__main__":
    app = HotelApp()
    app.mainloop()
