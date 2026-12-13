import sys
import argparse
import copy

class ContextDict(dict):
    def __init__(self, *args, order=[], **kwargs):
        self.__ORDER = copy.deepcopy(order)
        super(ContextDict, self).__init__(*args, **kwargs)

    def copy(self):
        return type(self)(self, order=self.__ORDER)

    def get_order(self):
        return self.__ORDER

    def extend_order(self, val):
        val_count = [t[0] for t in self.__ORDER].count(val)

        self.__ORDER.append((val, val_count))

class ContextualParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        self._context_counters = dict()
        self._current_args = None
        super(ContextualParser, self).__init__(*args, **kwargs)

    def _parse_known_args(self, arg_strings, *args, **kwargs):
        def clean_up():
            self._context_counters = dict()
            self._current_args = None

        context_needed = False
        for idx, action in enumerate(self._actions):
            if hasattr(action, "_requires_context"):
                if action._requires_context:
                    self._context_counters[action.dest] = 0
                    context_needed = True

        if context_needed:
            self._current_args = arg_strings

        try:
            out = super(ContextualParser, self)._parse_known_args(arg_strings, *args, **kwargs)
        except Exception as e:
            clean_up()
            raise e

        # Ensure contextual args contain dicts with lists of valid lengths
        # (equal to lengths of their context)
        for context_arg in self._context_counters:
            for gidx, group in enumerate(out[0].__dict__[context_arg]):
                try:
                    grlen = len(out[0].__dict__[group])
                except TypeError:
                    grlen = 1

                contlen = len(out[0].__dict__[context_arg][group])

                out[0].__dict__[context_arg][group] += [None]*(grlen-contlen)

        clean_up()
        return out

class ContextualAction(argparse.Action):
    def __init__(self, option_strings, dest, nargs=None, const=None, type=None,
            choices=None, required=False, help=None, metavar=None,
            deprecated=False, context=None):
        if context is None:
            raise ValueError("ContextualAction requires 'context' parameter, (an instance of argparse.Action, e.g. as returned by ContextualParser.add_argument() or an iterable of those) specifying the option to which ContextualAction is bound.")

        if isinstance(context, argparse.Action):
            context = [context]

        if any([True if not c.option_strings else False for c in context]):
            raise ValueError("Positional parameters cannot be a context to ContextualAction.")

        self.contexts = context
        self._requires_context = True # Need to set that to receive args list

        super(ContextualAction, self).__init__(option_strings, dest, nargs=nargs, const=const,
            type=type, choices=choices, required=required, help=help, metavar=metavar,
            default=dict(), deprecated=deprecated)

    def __call__(self, parser, namespace, values, option_string=None):
        pairs = getattr(namespace, self.dest)
        if not pairs:
            pairs = ContextDict()

        pairs = pairs.copy()

        counter = parser._context_counters[self.dest]
        parser._context_counters[self.dest] += 1 # Increment counter, so future uses of this argument don't refer to this same instance

        current_counter = 0
        a_pos = None
        for idx1, arg in enumerate(parser._current_args):
            argdat = parser._parse_optional(arg)

            if a_pos != None: break
            elif argdat is None: continue

            for idx2, a in enumerate(argdat):
                if a[0] == self:
                    if current_counter < counter:
                        current_counter += 1
                    else:
                        a_pos = (idx1, idx2)

        if a_pos is None:
            raise argparse.ArgumentError(self, "Could not find own argument, are you using argument cramping? (e.g. '-xyz' instead of '-x -y -z')(this is not supported in conjunction with contextual arguments)")

        c_dat = None
        for idx1, arg in list(enumerate(parser._current_args[:a_pos[0]+1]))[::-1]:
            argdat = parser._parse_optional(arg)

            if argdat is None:  continue

            for idx2, a in list(enumerate(argdat))[::-1]:
                if idx1 == 0 and idx2 >= a_pos[1]: continue
                elif a[0] in self.contexts:
                    c_dat = (idx1, idx2, a[0])
                    break

            if c_dat is not None: break

        if c_dat is None:
            raise argparse.ArgumentError(self, "Contextual argument used without context. This argument may only be used after " + " or ".join([c.option_strings[0] for c in self.contexts]))

        c_idx = 0
        for idx1, arg in enumerate(parser._current_args[:c_dat[0]]):
            argdat = parser._parse_optional(arg)

            if argdat is None: continue

            for idx2, a in enumerate(argdat):
                if a[0] == c_dat[2]:
                    c_idx += 1

        contlst = pairs.get(c_dat[2].dest, list())

        if len(contlst) <= c_idx:
            contlst = contlst + [None]*(c_idx-len(contlst))
            contlst.append(values)
        else:
            contlst[c_idx] = values


        pairs[c_dat[2].dest] = contlst
        pairs.extend_order(c_dat[2].dest)

        setattr(namespace, self.dest, pairs)


class ContextualStoreConstAction(ContextualAction):
    def __init__(self, option_strings, dest, const=None, required=False,
            help=None, metavar=None, deprecated=False, context=None):

        super(ContextualStoreConstAction, self).__init__(option_strings, dest, nargs=0, const=const,
            required=required, help=help, metavar=metavar, deprecated=deprecated, context=context)

    def __call__(self, parser, namespace, values, option_string=None):
        super(ContextualStoreConstAction, self).__call__(parser, namespace, self.const, option_string)


#def parse_args():
#    parser = ContextualParser()
#    act1 = parser.add_argument('--input', action='append', nargs='+')
#    act2 = parser.add_argument('--output', action='append', nargs='+')
#    parser.add_argument('-x', action='store_true')
#    parser.add_argument('-a', action=ContextualAction, context=[act1, act2])
#    parser.add_argument('-b', action=ContextualStoreConstAction, const=True, context=[act1, act2])
#    return parser.parse_args()
#
#args = parse_args()
#print(args)
