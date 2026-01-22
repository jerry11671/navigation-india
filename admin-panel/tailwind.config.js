/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{html,js,ts,jsx,tsx}",
    "./public/index.html",
  ],
  theme: {
    borderWidth: {
      DEFAULT: '1px',
      '0': '0',
      '2': '2px',
      '3': '3px',
      '4': '4px',
      '6': '6px',
      '8': '8px',
    },
    extend: {
      fontFamily: {
        alata: ['Alata', 'sans-serif'],
        candal: ['Candal', 'sans-serif'],
        'changa-one': ['"Changa One"', 'sans-serif'],
        exo: ['Exo', 'sans-serif'],
        inter: ['Inter', 'sans-serif'],
        'josefin-sans': ['"Josefin Sans"', 'sans-serif'],
        'josefin-slab': ['"Josefin Slab"', 'serif'],
        jost: ['Jost', 'sans-serif'],
        kanit: ['Kanit', 'sans-serif'],
        montserrat: ['Montserrat', 'sans-serif'],
        nunito: ['Nunito', 'sans-serif'],
        poppins: ['Poppins', 'sans-serif'],
        raleway: ['Raleway', 'sans-serif'],
        rubik: ['Rubik', 'sans-serif'],
        sarala: ['Sarala', 'sans-serif'],
      },
      colors: {
        'regal-blue': '#03347E',
        'm-blue': '#0E60A8',
        'light-yellow': '#FFB400',
        'dark-yellow': '#FF8C00',
        'dark-gray': '#555555',
        'light-gray': '#F6F6F6',
        'enquiry': '#E0CA0047',
        'enquiry-border': '#A1A1A1',
        'enquiry-button': '#E98137',
        'light-blue': '#0E60A817',
        'light-blue-2': '#1B07FF26',
        'light-white': '#D9D9D966',
        'sky-blue': '#EBF3FF',
        'yellow-2': '#FFB400CC',
        'input-border': '#0000001F',
        'gray-3': '#494949',
        'login-blue': '#F2F5FF',
        'login-input-blue': '#D9EDFF',
        'label-gray': '#403F3F',
        'input-gray': '#8D8D8D',
        'profile-gray': '#636060',
        'profile-item-gray': '#747272',
        'remove-yellow': 'rgba(224, 202, 0, 0.28)',
        'water-blue': '#38A3A5',

      },
      boxShadow: {
        'custom': '0px 12px 45px 0px #00000040',
        'custom-2': '0px 4px 25px 0px #00000066',
        'custom-3': '0px 4px 15px 0px #00000080',
        'yellow-1': '0px 12px 45px 0px #FFB400BF',
        'custom-4': '0px 10px 25px 0px #00000040',
        'custom-contact': '0px 4px 15px 0px #00000040',
        'custom-login': '0px 12px 45px 0px #00000059',

      },
      backgroundImage: {
        'custom-gradient': `linear-gradient(0deg, #D6FFCC, #D6FFCC), 
                           linear-gradient(0deg, rgba(0, 0, 0, 0.2), rgba(0, 0, 0, 0.2))`,
      },
      borderRadius: {
        'custom': '16px 150px 300px 16px',
      },

    },
  },
  plugins: [],
}

// const withMT = require("@material-tailwind/react/utils/withMT");
 
// module.exports = withMT({
//   content: ["./src/**/*.{js,jsx,ts,tsx}"],
//   theme: {
//     extend: {},
//   },
//   plugins: [],
// });