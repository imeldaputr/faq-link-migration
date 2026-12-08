# FAQ Anchor Navigation

A lightweight JavaScript solution for automatically opening HTML `<details>` elements when navigating to a specific question through a URL hash.

## How It Works

- Reads the URL hash when the page loads.
- Finds the corresponding HTML element by ID.
- Automatically opens the element if it is a `<details>` element.
- Listens for `hashchange` events to support navigation between questions.

## Usage

Add the following script after the FAQ HTML markup:

```html
<script>
document.addEventListener('DOMContentLoaded', function () {
  function openFaqFromHash() {
    const id = decodeURIComponent(window.location.hash.slice(1));
    if (!id) return;

    const element = document.getElementById(id);

    if (element && element.matches('.ths-faq__item')) {
      element.open = true;
    }
  }

  openFaqFromHash();
  window.addEventListener('hashchange', openFaqFromHash);
});
</script>
```

Ensure that each FAQ `<details>` element has a unique ID and the class `.ths-faq__item`.

## Example

A link such as:

`https://example.com/faq#question-one`

automatically opens the FAQ element with `id="question-one"`.

## Requirements

- Standard HTML `<details>` elements.
- Unique IDs for FAQ questions.
- JavaScript enabled in the browser.

test
