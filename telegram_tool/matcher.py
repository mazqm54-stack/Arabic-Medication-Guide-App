"""
LNF (Libyan National Formulary) Verification Module
Performs objective offline validation of proposed medicine names against worker/src/libyan_drugs_data.json
"""

import json
import os
import re
from typing import Dict, Any, Tuple, Optional, List

def levenshtein_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        dp[i][0] = i
    for j in range(len(b) + 1):
        dp[0][j] = j
        
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,      # deletion
                dp[i][j - 1] + 1,      # insertion
                dp[i - 1][j - 1] + cost # substitution
            )
    return dp[len(a)][len(b)]

class LnfVerifier:
    def __init__(self, dataset_path: Optional[str] = None):
        if dataset_path is None:
            # Default to worker/src/libyan_drugs_data.json
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            dataset_path = os.path.join(base_dir, "worker", "src", "libyan_drugs_data.json")
            
        if not os.path.exists(dataset_path):
            raise FileNotFoundError(f"LNF dataset not found at {dataset_path}")
            
        with open(dataset_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        self.generics: Dict[str, Any] = data.get("generics", {})
        self.brands: Dict[str, Any] = data.get("brands", {})
        
        # Precompute normalized key sets
        self.brand_keys = list(self.brands.keys())
        self.generic_keys = list(self.generics.keys())

    @staticmethod
    def strip_strength_and_form(text: str) -> str:
        if not text:
            return ""
        s = text.lower()
        # Strip Rx prefix
        s = re.sub(r"^r[/\\]?\s+", " ", s, flags=re.IGNORECASE)
        # Strip dosages with units: 500mg, 5ml, 10mcg, 5%, etc.
        s = re.sub(r"\b\d+(\.\d+)?\s*(mg|g|mcg|ml|iu|%)\b", " ", s, flags=re.IGNORECASE)
        # Strip frequency/dosage patterns: 1x3, 1 x 3, 2x, 1x
        s = re.sub(r"\b\d+\s*x\s*\d+(\s*x\s*\d+)?\b", " ", s, flags=re.IGNORECASE)
        s = re.sub(r"\b\d+\s*x\b", " ", s, flags=re.IGNORECASE)
        s = re.sub(r"\bx\s*\d+\b", " ", s, flags=re.IGNORECASE)
        # Strip duration shorthand: 3m, 5d, 7j, 1cp
        s = re.sub(r"\b\d+\s*(m|j|d|h|c\.?c\.?)\b", " ", s, flags=re.IGNORECASE)
        # Strip isolated numbers
        s = re.sub(r"\b\d+\b", " ", s)
        # Strip form tokens
        forms_pattern = (
            r"\b(tabs?|tablets?|caps?|capsules?|cp|cps|comp|syrups?|syr|syp|suspensions?|susp|"
            r"injections?|inj|ampoules?|amp|vials?|vial|ointments?|oint|creams?|cr|suppositories?|supp|"
            r"sachets?|sach|drops|gtt|sol|solutions?|lotions?|lotion|gels?|gel|sprays?|patch|inh|inhalers?|eff)\b"
        )
        s = re.sub(forms_pattern, " ", s, flags=re.IGNORECASE)
        # Strip direction keywords: od, bid, tid, qid, etc.
        s = re.sub(r"\b(x|sos|prn|od|qd|bid|tid|qid|hs|ac|pc|po|im|iv|sc)\b", " ", s, flags=re.IGNORECASE)
        # Clean special chars and multiple spaces
        s = re.sub(r"[^a-z\s]", " ", s)
        return " ".join(s.split())

    @staticmethod
    def extract_form_token(text: str) -> Optional[str]:
        if not text:
            return None
        t = text.lower()
        if re.search(r"\b(tab|tabs|tablet|tablets|cp|cps|comp)\b", t):
            return "tablet"
        if re.search(r"\b(cap|caps|capsule|capsules)\b", t):
            return "capsule"
        if re.search(r"\b(syr|syp|syrup|syrups)\b", t):
            return "syrup"
        if re.search(r"\b(susp|suspension|suspensions)\b", t):
            return "suspension"
        if re.search(r"\b(inj|injection|injections|amp|ampoule|vial)\b", t):
            return "injection"
        if re.search(r"\b(cr|cream|creams)\b", t):
            return "cream"
        if re.search(r"\b(oint|ointment|ointments)\b", t):
            return "ointment"
        if re.search(r"\b(gel|gels)\b", t):
            return "gel"
        if re.search(r"\b(drop|drops|gtt)\b", t):
            return "drops"
        if re.search(r"\b(supp|suppository|suppositories)\b", t):
            return "suppository"
        if re.search(r"\b(sach|sachet|sachets)\b", t):
            return "sachet"
        if re.search(r"\b(inh|inhaler|inhalers|spray|sprays)\b", t):
            return "inhaler"
        return None

    def check_form_matches(self, form_token: Optional[str], entry_forms: List[str]) -> str:
        """
        Returns 'yes', 'no', or 'unknown'
        """
        if not form_token:
            return "unknown"
        if not entry_forms:
            return "unknown"
            
        token_str = form_token.lower()
        all_forms_text = " ".join(entry_forms).lower()
        
        # Mapping token to search substrings
        synonyms = {
            "tablet": ["tablet", "tab", "comp"],
            "capsule": ["capsule", "cap"],
            "syrup": ["syrup", "syr", "liquid", "oral solution"],
            "suspension": ["suspension", "susp"],
            "injection": ["injection", "inj", "ampoule", "vial", "iv", "im", "solution for injection"],
            "cream": ["cream", "cr"],
            "ointment": ["ointment", "oint"],
            "gel": ["gel"],
            "drops": ["drop", "gtt", "eye drop", "ear drop", "nasal drop"],
            "suppository": ["suppository", "supp"],
            "sachet": ["sachet", "powder for oral"],
            "inhaler": ["inhaler", "spray", "aerosol", "inhalation"]
        }
        
        candidates = synonyms.get(token_str, [token_str])
        for cand in candidates:
            if cand in all_forms_text:
                return "yes"
        return "no"

    def verify_single_name(self, raw_name: str) -> Dict[str, Any]:
        """
        Verifies a single proposed name string against LNF.
        Returns:
            match_type: 'yes' | 'close' | 'no'
            form_ok: 'yes' | 'no' | 'unknown'
            matched_entry: entry name or ''
        """
        clean_name = self.strip_strength_and_form(raw_name)
        form_token = self.extract_form_token(raw_name)
        
        if not clean_name or len(clean_name) < 3:
            return {
                "match_type": "no",
                "form_ok": "unknown",
                "matched_entry": "",
                "clean_name": clean_name
            }
            
        # 1. Exact brand check
        if clean_name in self.brands:
            b_entry = self.brands[clean_name]
            f_ok = self.check_form_matches(form_token, b_entry.get("f", []))
            return {
                "match_type": "yes",
                "form_ok": f_ok,
                "matched_entry": b_entry.get("b", clean_name),
                "clean_name": clean_name
            }
            
        # 2. Exact generic check
        if clean_name in self.generics:
            g_entry = self.generics[clean_name]
            f_ok = self.check_form_matches(form_token, g_entry.get("f", []))
            return {
                "match_type": "yes",
                "form_ok": f_ok,
                "matched_entry": g_entry.get("i", clean_name),
                "clean_name": clean_name
            }
            
        # 3. Fuzzy check across brands and generics
        best_dist = 999
        best_entry = None
        best_forms = []
        best_name = ""
        
        # Max allowed distance: 1 for length 4-6, 2 for length 7+
        max_dist = 2 if len(clean_name) >= 7 else (1 if len(clean_name) >= 4 else 0)
        
        if max_dist > 0:
            for b_key in self.brand_keys:
                if abs(len(b_key) - len(clean_name)) > max_dist:
                    continue
                d = levenshtein_distance(clean_name, b_key)
                if d < best_dist and d <= max_dist:
                    best_dist = d
                    best_entry = self.brands[b_key]
                    best_name = best_entry.get("b", b_key)
                    best_forms = best_entry.get("f", [])
                    if d == 1:
                        break
                        
            if best_dist > 1:
                for g_key in self.generic_keys:
                    if abs(len(g_key) - len(clean_name)) > max_dist:
                        continue
                    d = levenshtein_distance(clean_name, g_key)
                    if d < best_dist and d <= max_dist:
                        best_dist = d
                        best_entry = self.generics[g_key]
                        best_name = best_entry.get("i", g_key)
                        best_forms = best_entry.get("f", [])
                        if d == 1:
                            break
                            
        if best_entry and best_dist <= max_dist:
            f_ok = self.check_form_matches(form_token, best_forms)
            return {
                "match_type": "close",
                "form_ok": f_ok,
                "matched_entry": best_name,
                "clean_name": clean_name
            }
            
        return {
            "match_type": "no",
            "form_ok": "unknown" if not form_token else "no",
            "matched_entry": "",
            "clean_name": clean_name
        }
