"""Varsamel: English to Serbian translation, in Latin or Cyrillic script.

    from varsamel import Translator
    translator = Translator('models')                       # the folder from the release download
    print(translator.translate('The meeting starts at 10 o\'clock.'))
    print(translator.translate('Could not open file %s.', script='cyrillic'))

Three models share one vocabulary:
  varsamel  the teacher and the small model together (weights 0.8 and 0.2), the best results
  teacher   210 M parameters, the best single model
  small     61 M parameters, the fastest

Text is split into sentences and each sentence is translated on its own. Software placeholders
(%s, %1, %2$d, %(name)s, {name}, ${VAR}) are kept exactly: beam search's candidates are checked and,
if needed, the exact placeholders are put back.
"""
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import sentencepiece as spm
import torch
from transformers import MarianMTModel

PAD, EOS = 0, 2
TAGS = {'latin': '>>srp_Latn<<', 'cyrillic': '>>srp_Cyrl<<'}
MODELS = {'varsamel': (('teacher', 0.8), ('small', 0.2)), 'teacher': (('teacher', 1.0),),
          'small': (('small', 1.0),)}

# Sentences --------------------------------------------------------------------------------------
# A sentence ends at . ! ? or … (with any closing quotes or brackets) before a space and a capital
# letter, digit or opening quote, unless the word before is an abbreviation or an initial.
BOUNDARY = re.compile(r'[.!?…]+["”’»)\]]*(?=\s+["“‘«(\[]?[A-Z0-9])')
ABBREVIATIONS = {'mr', 'mrs', 'ms', 'dr', 'prof', 'st', 'jr', 'sr', 'vs', 'etc', 'e.g', 'i.e', 'no', 'nos', 'fig',
                 'vol', 'p', 'pp', 'ch', 'ed', 'eds', 'cf', 'approx', 'jan', 'feb', 'mar', 'apr', 'jun', 'jul',
                 'aug', 'sep', 'sept', 'oct', 'nov', 'dec', 'u.s', 'u.k', 'inc', 'ltd', 'co', 'gen', 'col', 'lt',
                 'sgt', 'rev', 'mt', 'ft', 'dept', 'univ'}


def sentences(text):
    """Split text into sentences; line breaks count as spaces."""
    text = ' '.join(text.split())
    parts, start = [], 0
    for match in BOUNDARY.finditer(text):
        word = text[start:match.end()].split()[-1].rstrip('"”’»)]').rstrip('.').lower()
        if match.group().startswith('.') and (word in ABBREVIATIONS or re.fullmatch(r'\w', word)):
            continue
        parts.append(text[start:match.end()].strip())
        start = match.end()
    if text[start:].strip():
        parts.append(text[start:].strip())
    return parts


# Placeholders -----------------------------------------------------------------------------------
# printf, Qt, indexed and named arguments. A space is not accepted as a sign flag: "20% off" is prose.
_PRINTF = r'[-+#0]*(?:[1-9]\d{0,2}|\*)?(?:\.(?:\d{1,3}|\*))?(?:hh|ll|[hljztL])?[diuoxXfFeEgGaAcsp]'
_TOKEN = re.compile(r'%%|%(?:\([A-Za-z_][\w.]*\)' + _PRINTF + r'|[1-9]\d?\$' + _PRINTF + r'|' + _PRINTF +
                    r'|L?[1-9]\d?)(?![A-Za-z0-9_$])')
_WORD = re.compile(r'[A-Za-z]{2,}')
_MARKUP = re.compile(r'</?[A-Za-z][^<>]*>|\|/\||\$\{|\{[A-Za-z_][\w.]*[!:}]')
OTHER = re.compile(r'\$\{[A-Za-z_]\w*\}|\{[A-Za-z_]\w*\}|\{\d{1,2}\}|\$[A-Z][A-Z0-9_]+')
LETTER = r'[A-Za-zЀ-ӿ]'
NUMBER = r'[-+#0]*(?:\d{1,3}|\*)?(?:\.(?:\d{1,3}|\*))?'
DAMAGED = re.compile(r'%\([^()\s]{1,40}\)' + NUMBER + LETTER + '{1,3}'
                     r'|%[1-9]\d?\$' + NUMBER + LETTER + '{1,3}'
                     r'|%' + NUMBER + LETTER + '{1,3}'
                     r'|%L?[1-9]\d?'
                     r'|\$\{[^{}\s]{1,40}\}|\{[^{}\s]{1,40}\}|\$' + LETTER + r'[\wЀ-ӿ]+')
LONE_PERCENT = re.compile(r'(?<!%)%(?![%\w(Ѐ-ӿ])')


def _tokens(text):
    """Exact % placeholders, or None when any percent syntax is ambiguous."""
    result, i = [], text.find('%')
    while i >= 0:
        match = _TOKEN.match(text, i)
        if match is None:
            return None
        result.append(match[0])
        i = text.find('%', match.end())
    return result


@lru_cache(maxsize=2048)
def _family(source):
    """printf, qt, indexed or named when the source is a clear format string, else None."""
    if '%' not in source or not 4 <= len(source) <= 240 or any(c in source for c in '\n\r\x00'):
        return None
    if _MARKUP.search(source):
        return None
    parts = _tokens(source)
    arguments = [p for p in parts or [] if p != '%%']
    if not arguments or len(arguments) > 6 or not _WORD.search(_TOKEN.sub(' ', source)):
        return None
    kinds = {'named' if p.startswith('%(') else 'indexed' if '$' in p else
             'qt' if re.fullmatch(r'%L?[1-9]\d?', p) else 'printf' for p in arguments}
    return kinds.pop() if len(kinds) == 1 else None


def placeholders(source):
    found = [t for t in _tokens(source) or [] if t != '%%'] if _family(source) else []
    return found + OTHER.findall(source)


def keeps_placeholders(source, target):
    """Same placeholders; printf arguments, which cannot be reordered, also in the same order."""
    family = _family(source)
    if family:
        a, b = _tokens(source), _tokens(target)
        if b is None or Counter(a) != Counter(b):
            return False
        if family == 'printf' and [p for p in a if p != '%%'] != [p for p in b if p != '%%']:
            return False
    return Counter(OTHER.findall(source)) == Counter(OTHER.findall(target))


def _repair(source, target):
    missing = Counter(placeholders(source))
    damaged = []
    for match in DAMAGED.finditer(target):
        if missing[match[0]] > 0:
            missing[match[0]] -= 1
        else:
            damaged.append(match)
    needed = []
    for placeholder in placeholders(source):
        if missing[placeholder] > 0:
            missing[placeholder] -= 1
            needed.append(placeholder)
    if len(damaged) != len(needed):
        return None
    for match, placeholder in zip(reversed(damaged), reversed(needed)):
        target = target[:match.start()] + placeholder + target[match.end():]
    for _ in range(source.count('%%') - target.count('%%')):
        target = LONE_PERCENT.sub('%%', target, count=1)
    return target if keeps_placeholders(source, target) else None


def choose(source, candidates):
    """The first candidate that keeps every placeholder, else the best one repaired, else the best one."""
    if not placeholders(source):
        return candidates[0]
    for candidate in candidates:
        if keeps_placeholders(source, candidate):
            return candidate
    return _repair(source, candidates[0]) or candidates[0]


# Decoding ---------------------------------------------------------------------------------------
@torch.inference_mode()
def beam_search(models, weights, src, beams, device, max_new_tokens=256):
    """Beam search over the weighted average of the models' next-piece log-probabilities.

    A finished translation is scored by its total log-probability divided by its length, and the search
    stops when no unfinished translation can beat the worst kept one, as in Hugging Face's beam search.
    Returns, for each source row, its finished translations as piece lists, best first.
    """
    cuda = device.type == 'cuda'
    batch, mask = src.size(0), (src != PAD).long()
    expand = torch.arange(batch, device=device).repeat_interleave(beams)
    with torch.autocast(device.type, dtype=torch.bfloat16, enabled=cuda):
        encoded = [m.get_encoder()(input_ids=src, attention_mask=mask).last_hidden_state[expand] for m in models]
    mask = mask[expand]
    tokens = torch.full((batch * beams, 1), PAD, dtype=torch.long, device=device)
    scores = torch.full((batch, beams), float('-inf'), device=device)
    scores[:, 0] = 0.0
    finished = [[] for _ in range(batch)]
    done = [False] * batch
    for step in range(max_new_tokens):
        logp = 0
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=cuda):
            for weight, model, enc in zip(weights, models, encoded):
                hidden = model.model.decoder(input_ids=tokens, encoder_hidden_states=enc,
                                             encoder_attention_mask=mask, use_cache=False).last_hidden_state
                logits = (model.lm_head(hidden[:, -1]) + model.final_logits_bias).float()
                logp = logp + weight * logits.log_softmax(-1)
        logp[:, PAD] = float('-inf')
        if step == max_new_tokens - 1:
            keep = logp[:, EOS].clone()
            logp.fill_(float('-inf'))
            logp[:, EOS] = keep
        vocab = logp.size(-1)
        top, index = (scores.view(-1, 1) + logp).view(batch, beams * vocab).topk(2 * beams, dim=-1)
        origin, piece = (index // vocab).tolist(), (index % vocab).tolist()
        top = top.tolist()
        new_scores = torch.full((batch, beams), float('-inf'), device=device)
        new_rows = torch.zeros((batch, beams), dtype=torch.long, device=device)
        new_pieces = torch.full((batch, beams), PAD, dtype=torch.long, device=device)
        for b in range(batch):
            if done[b]:
                continue
            filled = 0
            for rank, (score, o, p) in enumerate(zip(top[b], origin[b], piece[b])):
                if score == float('-inf') or filled == beams:
                    break
                row = b * beams + o
                if p == EOS:
                    if rank < beams:
                        sequence = tokens[row, 1:].tolist()
                        finished[b].append((score / (len(sequence) + 1), sequence))
                        finished[b] = sorted(finished[b], key=lambda x: -x[0])[:beams]
                else:
                    new_scores[b, filled], new_rows[b, filled], new_pieces[b, filled] = score, row, p
                    filled += 1
            if len(finished[b]) >= beams and finished[b][-1][0] >= new_scores[b, 0].item() / (step + 1):
                done[b] = True
        if all(done):
            break
        tokens = torch.cat([tokens[new_rows.view(-1)], new_pieces.view(-1, 1)], dim=1)
        scores = new_scores
    for b in range(batch):
        if not finished[b]:
            finished[b] = [(0.0, tokens[b * beams, 1:].tolist())]
    return [[sequence for _, sequence in sorted(f, key=lambda x: -x[0])] for f in finished]


class Translator:
    """Load a Varsamel model from the release folder and translate English text."""

    def __init__(self, folder='models', model='varsamel', device=None):
        folder = Path(folder)
        if model not in MODELS:
            raise ValueError(f'model must be one of {", ".join(MODELS)}')
        self.device = torch.device(device or ('cuda' if torch.cuda.is_available() else 'cpu'))
        self.processor = spm.SentencePieceProcessor(model_file=str(folder / 'varsamel.spm'))
        self.models = [MarianMTModel.from_pretrained(folder / name).to(self.device).eval() for name, _ in MODELS[model]]
        self.weights = [weight for _, weight in MODELS[model]]

    def _candidates(self, parts, script, beams):
        tag = self.processor.piece_to_id(TAGS[script])
        ids = [[tag] + self.processor.encode(s)[:254] + [EOS] for s in parts]
        width = max(map(len, ids))
        src = torch.tensor([i + [PAD] * (width - len(i)) for i in ids], device=self.device)
        if len(self.models) == 1:
            # One model: Hugging Face's own beam search, which gives the same result faster.
            with torch.inference_mode(), torch.autocast(self.device.type, dtype=torch.bfloat16,
                                                         enabled=self.device.type == 'cuda'):
                generated = self.models[0].generate(input_ids=src, attention_mask=(src != PAD).long(),
                                                    num_beams=beams, num_return_sequences=beams,
                                                    max_new_tokens=256, do_sample=False)
            rows = [row.tolist() for row in generated]
            found = [rows[k * beams:(k + 1) * beams] for k in range(len(parts))]
        else:
            found = beam_search(self.models, self.weights, src, beams, self.device)
        return [[self.processor.decode([t for t in c if t > EOS]) for c in f] for f in found]

    def translate(self, text, script='latin', beams=4, batch=32):
        """Translate English text into Serbian in 'latin' or 'cyrillic' script."""
        if script not in TAGS:
            raise ValueError("script must be 'latin' or 'cyrillic'")
        parts = sentences(text)
        output = []
        for start in range(0, len(parts), batch):
            chunk = parts[start:start + batch]
            output += [choose(s, c) for s, c in zip(chunk, self._candidates(chunk, script, beams))]
        return ' '.join(output)
