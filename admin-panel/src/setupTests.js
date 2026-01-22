// jest-dom adds custom jest matchers for asserting on DOM nodes.
// allows you to do things like:
// expect(element).toHaveTextContent(/react/i)
// learn more: https://github.com/testing-library/jest-dom
import '@testing-library/jest-dom';

jest.mock('axios', () => {
  const axiosMock = {
    create: jest.fn(() => axiosMock),
    request: jest.fn(),
    get: jest.fn(() => Promise.resolve({ data: null })),
    delete: jest.fn(() => Promise.resolve({ data: null })),
    head: jest.fn(() => Promise.resolve({ data: null })),
    options: jest.fn(() => Promise.resolve({ data: null })),
    post: jest.fn(() => Promise.resolve({ data: null })),
    put: jest.fn(() => Promise.resolve({ data: null })),
    patch: jest.fn(() => Promise.resolve({ data: null })),
    defaults: {},
    interceptors: {
      request: { use: jest.fn(), eject: jest.fn() },
      response: { use: jest.fn(), eject: jest.fn() },
    },
  };

  return axiosMock;
});

jest.mock('@ckeditor/ckeditor5-react', () => {
  return {
    __esModule: true,
    CKEditor: () => null,
  };
});

jest.mock('@ckeditor/ckeditor5-build-classic', () => {
  return function ClassicEditor() {};
});

jest.mock('reactflow', () => {
  const React = require('react');

  return {
    __esModule: true,
    default: ({ children }) => React.createElement('div', { 'data-testid': 'reactflow' }, children),
    Background: () => null,
    Controls: () => null,
    MiniMap: () => null,
    MarkerType: { ArrowClosed: 'arrowclosed' },
    useEdgesState: (initial) => [initial || [], jest.fn(), jest.fn()],
    useNodesState: (initial) => [initial || [], jest.fn(), jest.fn()],
  };
});

jest.mock('dagre', () => {
  const Graph = function Graph() {
    this.setDefaultEdgeLabel = () => {};
    this.setGraph = () => {};
    this.setNode = () => {};
    this.setEdge = () => {};
    this.node = () => null;
  };

  return {
    __esModule: true,
    default: {
      graphlib: { Graph },
      layout: () => {},
    },
  };
});

beforeEach(() => {
  const axios = require('axios');
  const resolved = () => Promise.resolve({ data: null });

  axios.request.mockImplementation(resolved);
  axios.get.mockImplementation(resolved);
  axios.delete.mockImplementation(resolved);
  axios.head.mockImplementation(resolved);
  axios.options.mockImplementation(resolved);
  axios.post.mockImplementation(resolved);
  axios.put.mockImplementation(resolved);
  axios.patch.mockImplementation(resolved);
  axios.create.mockImplementation(() => axios);
});
