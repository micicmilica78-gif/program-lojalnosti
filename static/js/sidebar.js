
const searchInput = document.getElementById('settingsSearch');

const sections = document.querySelectorAll('.navigation-section');

const navLinks = document.querySelectorAll('.nav-link');


// ==========================================
// SEARCH
// ==========================================

if (searchInput) {

    searchInput.addEventListener('input', function () {

        const searchValue = this.value.toLowerCase().trim();

        sections.forEach(section => {

            const details = section.querySelector('details');
            const summary = details.querySelector('summary');
            const links = section.querySelectorAll('.nav-link');

            const categoryMatches = summary.textContent
                .toLowerCase()
                .includes(searchValue);

            let sectionHasMatch = false;

            links.forEach(link => {

                const linkMatches = link.textContent
                    .toLowerCase()
                    .includes(searchValue);

                const matches =
                    searchValue === '' ||
                    categoryMatches ||
                    linkMatches;

                link.hidden = !matches;

                if (matches) {
                    sectionHasMatch = true;
                }

            });


            // SHOW OR HIDE CATEGORY
            section.hidden =
                searchValue !== '' && !sectionHasMatch;


            // OPEN MATCHING CATEGORIES
            if (searchValue !== '' && sectionHasMatch) {
                details.open = true;
            }


            // CLOSE CATEGORIES WHEN SEARCH IS CLEARED
            if (searchValue === '') {
                details.open = false;
            }

        });

    });

}


// ==========================================
// SELECT SUBITEM
// ==========================================

navLinks.forEach(link => {

    link.addEventListener('click', function (event) {

        // Placeholder links do not navigate.
        if (this.getAttribute('href') === '#') {

            event.preventDefault();

        } else {

            return;

        }

        navLinks.forEach(item => {
            item.classList.remove('active');
        });

        this.classList.add('active');

    });

});
