import numpy as np
import Levenshtein
import re
import pandas as pd


class Entity:
    def __init__(self, name):
        self.name = name
        self.tags = set()
        self.keywords = set()
        self.add_keyword(name)

    def rename(self, new_name):
        self.remove_keyword(self.name)
        self.name = new_name
        self.add_keyword(new_name)

    def add_keyword(self, kw):
        self.keywords.add(kw.lower().strip())

    def remove_keyword(self, kw):
        self.keywords.remove(kw.lower().strip())

    def add_tag(self, tag):
        self.tags.add(tag)

    def matches(self, expression, lev=0, lev_perc=0):
        expression = expression.lower().strip()
        for kw in self.keywords:
            if kw == expression:
                return 4
            elif kw in expression:
                return 3
            ld = Levenshtein.distance(expression, kw)
            if lev_perc > 0:
                if ld / min(len(kw), len(expression)) <= lev_perc:
                    return 2
            if lev > 0:
                if ld <= lev:
                    return 1
        return 0
    
    def merge(self, other):
        self.add_keyword(other.name)
        for kw in other.keywords:
            self.add_keyword(kw)
    
    def __str__(self):
        return self.name
    
    def __repr__(self):
        return self.__str__()
    
    def __eq__(self, value):
        if isinstance(value, str):
            return self.matches(value) == 4
        elif isinstance(value, Entity):
            return self.name == value.name

class BankingStatement:
    COMPANY_PATTERNS = [
        # company forms
        re.compile("(?P<name>.+?) (?P<keyword>g?mbh)", re.IGNORECASE),
        re.compile("(?P<name>.+?) (?P<keyword>AG)", re.IGNORECASE),
        re.compile("(?P<name>.+?) (?P<keyword>Aktiengesellschaft)", re.IGNORECASE),
        re.compile("(?P<name>.+?) (?P<keyword>Co\.? ?KG)", re.IGNORECASE),
        re.compile("(?P<name>.+?) (?P<keyword>oHG)", re.IGNORECASE),
        re.compile("(?P<name>.+?) (?P<keyword>SE)", re.IGNORECASE),
        # thanking
        re.compile("(?P<name>.+?) (?P<keyword>sagt danke)", re.IGNORECASE),
        re.compile("(?P<name>.+?) (?P<keyword>-? ?danke)", re.IGNORECASE),
        re.compile("(?P<keyword>danke) (?P<name>.+)", re.IGNORECASE)
    ]
    # card payment companies
    IGNORED = [
        "nexi germany gmbh",
        "nexi germany",
        "schyra einzelhandels",
        "sg-vr payment",
        "sg - vr payment",
        "scl-vr payment"
    ]
    
    def __init__(self, receiver, statement, amount, date=""):
        self.__raw_receiver = receiver
        self.__raw_statement = statement
        self.tags = set()
        self.find_company()
        self.amount = str(amount)
        self.date = str(date)
        
    def add_tag(self, tag):
        self.tags.add(tag)

    def is_income(self):
        return self.amount > 0

    def find_company(self):
        self.company = None
        for p in self.COMPANY_PATTERNS:
            m = re.search(p, self.__raw_receiver)
            if m:
                comp = m.group("name").strip().lower()
                if len(comp) <= 64 and comp not in self.IGNORED:
                    self.company = comp
                    return
            m = re.search(p, self.__raw_statement)
            if m:
                comp = m.group("name").strip().lower()
                if len(comp) <= 64 and comp not in self.IGNORED:
                    self.company = comp
                    return
                
    def is_covered(self):
        return self.company is not None
    
    def get_statement(self):
        return self.__raw_statement
    
    def get_receiver(self):
        return self.__raw_receiver
    
    def get_amount(self):
        return self.amount
    
    def get_company(self):
        return self.company
    
    def get_date(self):
        return self.date

class Category:
    def __init__(self, name):
        self.name = name
        self.__entities = []
        self.__tags = []

    def add_entity(self, entity: Entity):
        self.__entities.append(entity)

    def add_tag(self, tag):
        self.__tags.append(tag)

    def matches(self, phrase):
        for ent in self.__entities:
            if ent == phrase:
                return True
        return False

class Categorizer:
    def __init__(self, df, rec_col="Auftraggeber/Empfaenger", 
                 sm_col="Verwendungszweck", am_col="Betrag", dt_col="Valuta"):
        # self.df = df[df[am_col] > 0]
        self.df = df.reset_index(drop=True)
        self.known_companies = []
        self.categories = []
        self.__rec_col = rec_col
        self.__sm_col = sm_col
        self.__am_col = am_col
        self.__dt_col = dt_col
        self.statements = []
        self.tags = []
        self.sort()
        self.refresh()

    def add_category(self, name):
        self.categories.append(Category(name))

    def get_category(self, name):
        for cat in self.categories:
            if cat.name == name:
                return cat
        return None
    
    def add_to_category(self, name, entity):
        if not isinstance(entity, Entity):
            entity = Entity(entity)
        cat = self.get_category(name)
        if cat is not None:
            cat.add_entity(entity)
            return True
        return False

    def get_statement(self, statement_text):
        rows = self.df[self.df[self.__sm_col]==statement_text]
        if len(rows) == 0:
            return None
        elif len(rows) > 1:
            raise Exception(f"Multiple matches found for {statement_text}")
        else:
            for sm in self.statements:
                if sm.get_statement().strip().lower()==statement_text.lower().strip().lower():
                    return sm
        return None
        
    def refresh(self):
        self.merge_companies()
        self.df["found"] = np.zeros(len(self.df), dtype=bool)
        for i, row in self.df.iterrows():
            matched = []
            for comp in self.known_companies:
                if comp.matches(row[self.__rec_col]) >= 3:
                    matched.append(comp)
                    if self.df.at[i, "found"]:
                        raise Exception(f"Double match at {row[self.__rec_col]} - {row[self.__sm_col]}: {matched}")
                    self.df.at[i, "found"] = True

    def add_entity(self, name, at_top=True):
        if self.find_company(name) is None:
            comp = Entity(name)
            if at_top:
                self.known_companies.insert(0, comp)
            else:
                self.known_companies.append(comp)

    def change_name(self, name, new_name):
        _comp = self.find_company(name)
        if _comp is not None:
            _comp.rename(new_name)

    def sort(self):
        self.statements = []
        for i, row in self.df.iterrows():
            if pd.isna(row[self.__rec_col]):
                print(self.df.columns)
            bs = BankingStatement(row[self.__rec_col], row[self.__sm_col], 
                                  row[self.__am_col], date=row[self.__dt_col])
            self.statements.append(bs)
            if bs.company is not None:
                if self.find_company(bs.company) is None:
                    comp = Entity(bs.company)
                    # comp.add_keyword(row[self.__rec_col])
                    self.known_companies.append(comp)
                self.df.at[i, "found"] = True

    def find_company(self, name):
        for _comp in self.known_companies:
            if _comp == name:
                return _comp
        return None
    
    def merge_companies(self, lev=1, lev_perc=0.1):
        rem = []
        for _c1 in self.known_companies:
            for _c2 in self.known_companies:
                if _c1 == _c2 or _c2 in rem or _c1 in rem:
                    continue
                if _c1.matches(_c2.name, lev=lev, lev_perc=lev_perc):
                    print(f"Merging {_c2} to {_c1}")
                    _c1.merge(_c2)
                    rem.append(_c2)
        for c in rem:
            self.known_companies.remove(c)

    def get_unsorted(self):
       return set(self.df[~self.df["found"]][self.__rec_col].tolist())
    
    def search_known(self, company):
        _company = None
        for c in self.known_companies:
            if c == company:
                _company = c
        if _company is None:
            raise Exception(f"No company with {company} known.")
        matches = []
        for i, row in self.df.iterrows():
            if _company.matches(row[self.__rec_col]) >= 3 or _company.matches(row[self.__sm_col]) >= 3:
                matches.append(row[self.__sm_col])
        return matches
    
    def search_unknown(self, receiver):
        _df = self.df[~self.df["found"]]
        _df = _df[_df[self.__rec_col] == receiver]
        return _df[self.__sm_col].tolist()
        

    @staticmethod
    def get_similarity(a, b):
        _a = Categorizer.prepare_phrase(a)
        _b = Categorizer.prepare_phrase(b)
        blocks = Levenshtein.matching_blocks(Levenshtein.editops(_a, _b), _a, _b)
        blocks = sum([__b.size if __b.size > 1 else 0 for __b in blocks])
        # blocks = sorted(blocks, key=lambda x: x.size, reverse=True)
        d = blocks / min(len(_a), len(_b))
        return d
    
    def get_lev(self, phrase):
        distances = []
        for _phrase in self._empfaenger:
            d = Levenshtein.distance(phrase, _phrase)
            distances.append(d)
        distances = np.array(distances)
        return distances
    
    @staticmethod
    def find_matches(items, keywords):
        parts = keywords.split(" ")
        matches = []
        for p_ori in items:
            found = True
            p = Categorizer.prepare_phrase(p_ori)
            for _p in parts:
                _p = Categorizer.prepare_phrase(_p)
                if _p not in p:
                    found = False
                    break
            if found:
                matches.append(p_ori)
        return matches
    
    def get_matches(self, phrase):
        unsorted_items = self.search_unknown(phrase)
        sorted_items = []
        try:
            sorted_items = self.search_known(phrase)
        except Exception:
            pass
        return unsorted_items, sorted_items