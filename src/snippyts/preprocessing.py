from collections.abc import Iterable
from doctest import testmod
from typing import Iterable as IterableType, List, Union

import numpy as np
from nltk import (
    download,
    sent_tokenize as splitter,
    wordpunct_tokenize as tokenizer
)
from statistics import quantiles

from .utilities import (
    UnsupportedInputShapeError,
    is_all_numerical_immutable,
    smart_cast_number,
    tryline
)

try:
    splitter("")
except Exception:
    download('punkt_tab')
    splitter("")


class KBinsEncoder:
    """
    Discretizes the data into `n_bins` using scikit-learn's `KBinsDiscretizer` class, and then replaces every input value with the value at the bin-th quantile, ensuring that the output vector
    - only has `n_bins` unique element but
    - has the same dimensionality as the original input vector.
    
    Parameters
    ----------
    n_bins : int, optional
        The number of bins into which the data will be grouped. Defaults to 10.
    
    Attributes
    ----------
    quantiles : np.array[int | float]
        The computed quantiles after fitting the data.

    discretizer : KBinsDiscretizer object
        The KBinsDiscretizer object for transforming the data.

    Raises
    ------
    UnsupportedInputShapeError
        Raised when trying to feed the `fit` a non-iterable object or an iterable
        containing objects of types other than `float` or `int`.

    Examples
    --------
    >>> kbe = KBinsEncoder(n_bins=3)
    >>> vals = [1, 1, 1, 1, 1.0, 1.0, 2.33, 2, 2, 2, 3, 3, 3, 4, 4, 10, 100]
    >>> kbe.fit(vals)

    >>> kbe = KBinsEncoder(n_bins=3)
    >>> try:
    ...   vals = [1, 1, 1, None, 1.0, 1.0, 2.33, 2, 'hello', 'world', 3, 3, 12]
    ...   kbe.fit(vals)
    ... except ValueError:
    ...   assert True

    >>> kbe = KBinsEncoder(n_bins=3)
    >>> vals = [1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4, 10, 100]
    >>> kbe.fit(vals)
    
    >>> kbe.quantiles
    [1.3333, 3, 100.0]

    >>> kbe.transform([1, 3, 7])
    [1.3333, 3, 3]
    
    >>> kbe.transform([1, 3, 88])
    [1.3333, 3, 100.0]

    >>> kbe.transform([1000, 100000, 0, 1, 1, 1, 0])
    [100.0, 100.0, 1.3333, 1.3333, 1.3333, 1.3333, 1.3333]

    >>> kbe.transform([1000, 100000, 0, 1, 2, 2, 0])
    [100.0, 100.0, 1.3333, 1.3333, 1.3333, 1.3333, 1.3333]
    
    """
    
    def __init__(self, n_bins: int = 10, rounding: int = 4) -> None:
        self.n_bins = n_bins
        self.rounding = rounding
        self.quantiles: np.array[int | float] = []


    def fit(self, x: IterableType[Union[float, int]]) -> None:
        """
        Fits the encoder by
        - calculating the quantiles and then
        - fitting the discretizer.

        Parameters
        ----------
        x : IterableType[Union[float, int]]
            The data to fit.
        
        Returns
        -------
        None.
        
        Raises
        ------
        UnsupportedInputShapeError
            Raised when trying to feed the `fit` a non-iterable object or an iterable
            containing objects of types other than `float` or `int`.

        """
        all_numerical_immutable = tryline(is_all_numerical_immutable, UnsupportedInputShapeError, x)
        if not all_numerical_immutable:
            raise UnsupportedInputShapeError(type(x), x)
        x = np.array(x).reshape(-1, 1)
        
        quantile = (1 / self.n_bins) * 100
        
        self.quantiles = []
        while len(self.quantiles) < self.n_bins:
            bin = np.percentile(x, quantile * (1 + len(self.quantiles)))
            self.quantiles.append(round(smart_cast_number(bin), self.rounding))
        self.quantiles = self.quantiles


    def transform(
        self, 
        x: IterableType[Union[float, int]]
    ) -> IterableType[Union[float, int]]:
        """
        Replaces every input value with the value at the bin-th quantile, ensuring the output vector only has `n_bins` unique elements, but the same dimensionality as the original input vector.

        Parameters
        ----------
        x : IterableType[Union[float, int]]
            The data to transform.

        Returns
        -------
        IterableType[Union[float, int]]
            The transformed data.
        
        Example
        -------
        >>> kbe = KBinsEncoder(n_bins=3)
        >>> vals = [1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4, 10, 100]
        >>> kbe.fit(vals)
        >>> kbe.transform([1, 2, 3])
        [1.3333, 1.3333, 3]
        
        """
        return type(x)(list(map(self._get_bin, x)))


    def _get_bin(self, val: Union[float, int]) -> Union[float, int]:
        arg, argval = None, 10**10
        for quantile in self.quantiles:
            distance = abs(val - quantile)
            if distance < argval:
                arg = quantile
                argval = distance
        return arg


    def fit_transform(
        self, 
        x: IterableType[Union[float, int]]
    ) -> IterableType[Union[float, int]]:
        """
        Fit the data and then transform it.

        Parameters
        ----------
        x : IterableType[Union[float, int]]
            The data to fit and transform.

        Returns
        -------
        IterableType[Union[float, int]]
            The transformed data.

        Example
        -------
        >>> kbe = KBinsEncoder(n_bins=3)
        >>> vals = [1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4, 10, 100]
        >>> transformed = kbe.fit_transform(vals)
        >>> assert transformed == [
        ...   1.3333, 1.3333, 1.3333, 1.3333, 1.3333, 1.3333, 
        ...   1.3333, 1.3333, 1.3333, 1.3333, 
        ...   3, 3, 3, 3, 3, 3, 100.0
        ... ]

        """
        self.fit(x)
        return self.transform(x)


def _extract_words(text: str, pad: bool) -> List[str]:
    words = []
    for token in tokenizer(text):
        is_alpha = token.isalpha()
        if is_alpha or pad:
            words.append(token if is_alpha else "#")
    return words

    
class Text:

    def __init__(self) -> None:
        return

    @classmethod
    def tokens(self, text: str | List[str]) -> List[str] | List[List[str]]:
        """
        If the input is a string, it splits it into a flat list of tokens using
        NLTK's `wordpunct_tokenize`, separating words, numbers and punctuation.
        If the input is a list of strings, it assumes each string is a full
        document and tokenizes each element independently.
        Therefore, in the latter case the return type is `List[List[str]]`, 
        where the outer list has the same length as the input collection.

        Parameters
        ----------
        text : str | List[str]
            The text (or collection of texts) to tokenize.

        Examples
        --------
        >>> Text.tokens("alpha beta gamma")
        ['alpha', 'beta', 'gamma']

        >>> Text.tokens(["alpha beta gamma"])
        [['alpha', 'beta', 'gamma']]

        >>> Text.tokens(["alpha beta", "gamma"])
        [['alpha', 'beta'], ['gamma']]

        >>> Text.tokens(["# ?", "."])
        [['#', '?'], ['.']]

        >>> try:
        ...   Text.tokens(["alpha beta", "gamma", None])
        ...   assert False
        ... except ValueError:
        ...   assert True

        >>> try:
        ...   Text.tokens(["alpha beta", 3, "gamma"])
        ...   assert False
        ... except ValueError:
        ...   assert True
        """
        if isinstance(text, str):
            return tokenizer(text)
        elif (
            isinstance(text, list)
            and all(isinstance(element, str) for element in text)
        ):
            return [tokenizer(element) for element in text]
        else:
            raise ValueError(
                f"Expected 'str' or 'List[str]' input, got '{type(text)}'"
            )

    @classmethod
    def words(
        self,
        text: str | List[str],
        pad: bool = True
    ) -> List[str] | List[List[str]]:
        """
        If the input is a string, it parses all tokens in that string and keeps only the
        alphabetic ones. Non-alphabetic tokens are replaced by `'#'` when `pad` is `True`,
        so that the output has the same length as the tokenized input.
        If the input is a list of strings, it assumes each string is a full document and
        applies the same logic to each element.
        Therefore, in the latter case the return type is `List[List[str]]`, where the outer
        list has the same length as the input collection.

        Parameters
        ----------
        text : str | List[str]
            The text (or collection of texts) to extract the words from.
        pad : bool, default=True
            If `True`, non-alphabetic tokens are replaced by `'#'` so the output length
            matches the input length; if `False`, they are dropped.

        Examples
        --------
        >>> Text.tokens("alpha 3 beta gamma 1.")
        ['alpha', '3', 'beta', 'gamma', '1', '.']

        >>> Text.words("alpha 3 beta gamma 1.")
        ['alpha', '#', 'beta', 'gamma', '#', '#']

        >>> Text.words("alpha 3 beta gamma 1.", pad=False)
        ['alpha', 'beta', 'gamma']

        >>> Text.words(["one example", "example number 2"], pad=True)
        [['one', 'example'], ['example', 'number', '#']]

        >>> Text.words(["one example", "example number 2"], pad=False)
        [['one', 'example'], ['example', 'number']]

        >>> try:
        ...   Text.words([["alpha beta", "gamma"]])
        ...   assert False
        ... except ValueError:
        ...   assert True

        """
        if isinstance(text, str):
            return _extract_words(text, pad)
        elif (
            isinstance(text, list)
            and all(isinstance(element, str) for element in text)
        ):
            return [_extract_words(element, pad) for element in text]
        else:
            raise ValueError(
                f"Expected 'str' or 'List[str]' input, got '{type(text)}'"
            )

    @classmethod
    def sentences(self, text: str | List[str]) -> List[str] | List[List[str]]:
        """
        If the input is a string, it splits it into a flat list of sentences
        using NLTK's `sent_tokenize`.
        If the input is a list of strings, it assumes each string is a full document
        and splits each element into its sentences.
        Therefore, in the latter case the return type is `List[List[str]]`, where the outer list has the same
        length as the input collection.

        Parameters
        ----------
        text : str | List[str]
            The text (or collection of texts) to split into sentences.

        Examples
        --------
        >>> text = "One sentence. Another sentence. What a great sentence! Is this a sentence?"
        >>> Text.sentences(text)
        ['One sentence.', 'Another sentence.', 'What a great sentence!', 'Is this a sentence?']
        
        >>> texts = [
        ...   "One sentence. Another sentence.",
        ...   "What a great sentence! Is this a sentence?"
        ... ]
        >>> Text.sentences(texts)
        [['One sentence.', 'Another sentence.'], ['What a great sentence!', 'Is this a sentence?']]
        """
        if isinstance(text, str):
            return splitter(text)
        elif (
            isinstance(text, list)
            and all(isinstance(element, str) for element in text)
        ):
            return list(map(splitter, text))
        else:
            raise ValueError(
                f"Expected 'str' or 'List[str]' input, got '{type(text)}'"
            )


if __name__ == '__main__':
    testmod()
