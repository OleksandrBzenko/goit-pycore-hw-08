from datetime import datetime, timedelta
from collections import UserDict
import pickle

# ==== Класи =====
class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)

class Name(Field):
    def __init__(self, value):
        if not value or not value.strip():
            raise ValueError("Name cannot be empty.")
        super().__init__(value)

class Phone(Field):
    def __init__(self, value):
        if not value.isdigit() or len(value) != 10:
            raise ValueError("Phone number must be 10 digits.")
        super().__init__(value)

class Birthday(Field):
    def __init__(self, value):
        try:
            datetime.strptime(value, "%d.%m.%Y")
            self.value = value
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone_str):
        self.phones.append(Phone(phone_str))

    def find_phone(self, phone_str):
        return next((p for p in self.phones if p.value == phone_str), None)

    def remove_phone(self, phone_str):
        phone = self.find_phone(phone_str)
        # phone = next((p for p in self.phones if p.value == phone_str), None)
        if phone:
            self.phones.remove(phone)
        else:
            raise ValueError(f"Phone {phone_str} not found")

    def edit_phone(self, old_phone_str, new_phone_str):
            phone = self.find_phone(old_phone_str)
            if phone:
                self.phones[self.phones.index(phone)] = Phone(new_phone_str)
                return
            raise ValueError(f"Phone {old_phone_str} not found")

    def add_birthday(self, birthday):
        self.birthday = Birthday(birthday)

    def __str__(self):
        phones_str = '; '.join(p.value for p in self.phones)
        birthday_str = f", birthday: {self.birthday.value}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones_str}{birthday_str}"

class AddressBook(UserDict):
    def add_record(self, record):
       self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name,None)   

    def delete(self, name):
        if name in self.data:
            del self.data[name]

    def __str__(self):
        return '\n'.join(str(record) for record in self.data.values())
    
    def get_upcoming_birthdays(self):
        today = datetime.today().date()
        upcoming_birthdays = []
        for record in self.data.values():
            if not record.birthday:# Пропускаємо контакти без дати
                continue 
            birthday_date = datetime.strptime(record.birthday.value, "%d.%m.%Y").date()  # Отримуємо дату нар. 
            birthday_this_year = birthday_date.replace(year=today.year)# Переносимо на поточний рік
            if birthday_this_year < today:# Якщо день народження вже минув цього року, беремо наступний рік
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)
            days_until_birthday = (birthday_this_year - today).days# Перевіряємо, чи в межах 7 днів
            if 0 <= days_until_birthday <= 7:# Перевірка чи вихідний
                congratulation_date = birthday_this_year
                if birthday_this_year.weekday() == 5:#переносимо на понеділок
                    congratulation_date = birthday_this_year + timedelta(days=2)
                elif birthday_this_year.weekday() == 6:
                    congratulation_date = birthday_this_year + timedelta(days=1)
                upcoming_birthdays.append({
                    'name': record.name.value,
                    'birthday': congratulation_date.strftime("%d.%m.%Y")
                })
        return upcoming_birthdays
    
# ===== Декоратор =====
def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Error: {e}"
        except IndexError:
            return "Error: Missing required argument(s)."
        except KeyError:
            return "Error: Contact not found."
        except AttributeError:
            return "Error: Contact not found."
        except Exception as e:
            return f"Error: {e}"
    return inner

# ===== Функції обробки =====
def parse_input(user_input):
    parts = user_input.strip().split()
    cmd = parts[0].lower() if parts else ""
    args = parts[1:]
    return cmd, args

@input_error
def add_contact(args, contacts):
    name, phone, *_ = args
    record = contacts.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        contacts.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message

@input_error
def change_contact(args, contacts):
    name, old_phone, new_phone, *_ = args
    record = contacts.find(name)
    record.edit_phone(old_phone, new_phone)
    return "Contact updated."

@input_error
def show_phone(args, contacts):
    name = args[0]
    record = contacts.find(name)
    return f"{name}: {', '.join(p.value for p in record.phones)}"
    
@input_error
def show_all(contacts):
    if not contacts.data:
        return "No contacts found."
    result = []
    for record in contacts.data.values():
        result.append(str(record))
    return "\n".join(result)

@input_error
def add_birthday(args, book):
    name, birthday, *_ = args
    record = book.find(name)
    record.add_birthday(birthday)
    return "Birthday added."

@input_error
def show_birthday(args, book):
    name = args[0]
    record = book.find(name)
    if record.birthday is None:
        return f"{name} has no birthday set."
    return f"{name}'s birthday: {record.birthday.value}"

@input_error
def birthdays(args, book):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next 7 days."
    result = []
    for item in upcoming:
        result.append(f"{item['name']}: {item['birthday']}")
    return "\n".join(result)

# ===== Функції серіалізації =====
def save_data(book, filename="addressbook.pkl"):
    with open(filename, "wb") as f:
        pickle.dump(book, f)

def load_data(filename="addressbook.pkl"):
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()  # Повернення нової адресної книги, якщо файл не знайдено

# ===== Головна функція =====
def main():
    book = load_data()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            save_data(book)
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        elif command == "":
            print("Please enter a command.")

        else:
            print("Invalid command.")

if __name__ == "__main__":
    main()